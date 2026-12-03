#!/usr/bin/env python3
"""Generate code from a hub contract schema (JSON Schema 2020-12 + x-* catalog).

One source, three targets (ADR 0002, 0006; work item B1):

  swift       Codable types in a namespace enum (Mailr, HavenKit, slyy-mo)
  rust-haven  plain Rust types with from_json / to_json over haven-core's own
              `crate::json::Value` (Haven bans serde, ground rule of slyy-haven)
  typebox     TypeBox 1.x schemas whose JSON equals the contract's $defs
              (slyy-desktop; replaces hand-edited TypeBox, ADR 0006)

Subcommands:

  gen     write (or --check) one generated file
  verify  CI gate for a consuming repo: the vendored schema must hash to the
          pin in the hub's compat/matrix.toml, and the generated file must be
          exactly what this generator makes from it

What the types cover: shapes, optionality, nullability, string enums (an
unknown value decodes to `unknown`, ADR 0002). What they do not: minLength,
pattern, minimum and similar value rules; those stay with the receiver's
validation. Decoders ignore unknown object keys, so a newer minor version on
the other side still decodes (same major is compatible).

Stdlib only (Python 3.11+), so CI needs no installs. Output is deterministic:
same schema + same generator version -> byte-identical file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

GENERATOR_VERSION = "2"

# ---------------------------------------------------------------------------
# Intermediate model: a schema node becomes one of these type references.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Ty:
    """Type reference. kind: string|integer|number|boolean|any|named|array|optional."""

    kind: str
    name: str = ""          # for kind == named
    inner: "Ty | None" = None  # for array / optional


@dataclass
class Field:
    json: str
    ty: Ty
    required: bool
    doc: str = ""


@dataclass
class Struct:
    name: str
    fields: list[Field]
    doc: str = ""


@dataclass
class Enum:
    name: str
    values: list[str]
    doc: str = ""


@dataclass
class Model:
    """All named types of one schema, in deterministic emission order."""

    types: dict[str, Struct | Enum] = field(default_factory=dict)
    aliases: dict[str, Ty] = field(default_factory=dict)  # def that is not a struct/enum


def pascal(s: str) -> str:
    """'signature_verified' / 'mtimeMs' / 'accept-edits' -> 'SignatureVerified' / 'MtimeMs' / 'AcceptEdits'."""
    parts = re.split(r"[^0-9A-Za-z]+", s)
    out = "".join(p[:1].upper() + p[1:] for p in parts if p)
    return out or "Value"


def camel(s: str) -> str:
    p = pascal(s)
    return p[:1].lower() + p[1:]


def snake(s: str) -> str:
    """'mtimeMs' -> 'mtime_ms', 'accept-edits' -> 'accept_edits'."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^0-9A-Za-z]+", "_", s).strip("_").lower()
    return s or "value"


def canon(node) -> str:
    """Structural key: same shape -> same named type (descriptions ignored)."""

    def strip(n):
        if isinstance(n, dict):
            return {k: strip(v) for k, v in n.items() if k != "description"}
        if isinstance(n, list):
            return [strip(x) for x in n]
        return n

    return json.dumps(strip(node), sort_keys=True)


def string_enum_values(node) -> list[str] | None:
    """Values of a closed string set: {"enum": [...]} or anyOf of string consts."""
    if isinstance(node.get("enum"), list) and all(isinstance(v, str) for v in node["enum"]):
        return list(node["enum"])
    alts = node.get("anyOf")
    if isinstance(alts, list) and alts and all(isinstance(a, dict) and isinstance(a.get("const"), str) for a in alts):
        return [a["const"] for a in alts]
    return None


class Builder:
    """Walks $defs and builds the Model. Inline objects get <Parent><Field> names."""

    def __init__(self, schema: dict):
        self.defs: dict = schema.get("$defs", {})
        self.model = Model()
        # Inline shapes identical to a top-level def reuse that def's name.
        self.def_by_shape = {canon(n): name for name, n in self.defs.items()}
        self.inline_by_shape: dict[str, str] = {}

    def build(self) -> Model:
        # Top-level enums first, so an inline enum with the same values takes the def's name.
        for name, node in self.defs.items():
            values = string_enum_values(node)
            if values is not None:
                self._enum(node, name, values, top=True)
        for name, node in self.defs.items():
            ty = self.ty(node, name, top=True)
            if ty.kind != "named" or ty.name != name:
                self.model.aliases[name] = ty
        return self.model

    def _unique(self, name: str) -> str:
        """Name for an inline type: never a def name (defs keep theirs), never taken twice."""
        base, n = name, 2
        while name in self.model.types or name in self.defs:
            name = f"{base}{n}"
            n += 1
        return name

    def ty(self, node, ctx: str, top: bool = False) -> Ty:
        if not isinstance(node, dict) or not node or set(node) <= {"description"}:
            return Ty("any")
        if "$ref" in node:
            ref = node["$ref"].rsplit("/", 1)[-1]
            target = self.defs[ref]
            return self.ty(target, ref, top=True)
        if not top:
            hit = self.def_by_shape.get(canon(node))
            if hit is not None:
                return self.ty(self.defs[hit], hit, top=True)
        values = string_enum_values(node)
        if values is not None:
            return self._enum(node, ctx, values, top)
        t = node.get("type")
        if isinstance(t, list):
            rest = [x for x in t if x != "null"]
            if "null" in t and len(rest) == 1:
                return Ty("optional", inner=self.ty({**node, "type": rest[0]}, ctx))
            return Ty("any")
        alts = node.get("anyOf")
        if isinstance(alts, list) and t != "object":
            non_null = [a for a in alts if a.get("type") != "null"]
            if len(non_null) == 1 and len(alts) == 2:
                return Ty("optional", inner=self.ty(non_null[0], ctx))
            return Ty("any")  # object unions (e.g. WorkspacePluginFilesResult): opaque here, typed in TypeBox
        if "const" in node:
            c = node["const"]
            return Ty("boolean") if isinstance(c, bool) else Ty("string") if isinstance(c, str) else Ty("number")
        if t == "object":
            if not node.get("properties"):
                return Ty("any")
            return self._struct(node, ctx, top)
        if t == "array":
            return Ty("array", inner=self.ty(node.get("items", {}), ctx + "Item"))
        if t in ("string", "integer", "number", "boolean"):
            return Ty(t)
        return Ty("any")

    def _enum(self, node, ctx: str, values: list[str], top: bool = False) -> Ty:
        key = "enum:" + json.dumps(values)
        if key in self.inline_by_shape:
            return Ty("named", self.inline_by_shape[key])
        name = ctx if top else self._unique(ctx)
        self.inline_by_shape[key] = name
        self.model.types[name] = Enum(name, values, node.get("description", ""))
        return Ty("named", name)

    def _struct(self, node, ctx: str, top: bool) -> Ty:
        key = canon(node)
        if not top and key in self.inline_by_shape:
            return Ty("named", self.inline_by_shape[key])
        name = ctx if top else self._unique(ctx)
        self.inline_by_shape.setdefault(key, name)
        st = Struct(name, [], node.get("description", ""))
        self.model.types[name] = st  # register first: recursion and order
        req = set(node.get("required", []))
        for prop, sub in node["properties"].items():
            fty = self.ty(sub, name + pascal(prop))
            st.fields.append(Field(prop, fty, prop in req, sub.get("description", "") if isinstance(sub, dict) else ""))
        return Ty("named", name)


# ---------------------------------------------------------------------------
# Catalog (x-methods, x-notifications, x-errors) shared by all targets.
# ---------------------------------------------------------------------------


def catalog(schema: dict):
    methods = list(schema.get("x-methods", {}).keys())
    server_requests = list(schema.get("x-server-requests", {}).keys())
    notifications = list(schema.get("x-notifications", {}).keys())
    errors: dict[str, int | str] = {}
    xe = schema.get("x-errors", {})
    if isinstance(xe, dict) and "codes" in xe:  # RACP: string codes in error.data
        errors = {k: k for k in xe["codes"]}
    elif isinstance(xe, dict):  # haven.v1: name -> JSON-RPC code
        errors = {k: v for k, v in xe.items() if isinstance(v, int)}
    return methods, server_requests, notifications, errors


def header_lines(schema_path: str, digest: str) -> list[str]:
    return [
        f"Generated from {schema_path} (sha256 {digest}) by mySlyy/.github",
        f"scripts/gen_contracts.py v{GENERATOR_VERSION}. Do not edit: change the hub schema and regenerate.",
    ]


# ---------------------------------------------------------------------------
# Swift
# ---------------------------------------------------------------------------

SWIFT_KEYWORDS = {
    "associatedtype", "class", "deinit", "enum", "extension", "fileprivate", "func", "import", "init", "inout",
    "internal", "let", "open", "operator", "private", "protocol", "public", "rethrows", "static", "struct",
    "subscript", "typealias", "var", "break", "case", "continue", "default", "defer", "do", "else",
    "fallthrough", "for", "guard", "if", "in", "repeat", "return", "switch", "where", "while", "as", "catch",
    "false", "is", "nil", "super", "throw", "throws", "true", "try",
}


def swift_ident(s: str) -> str:
    c = camel(s)
    if c[0].isdigit():
        c = "v" + c
    return f"`{c}`" if c in SWIFT_KEYWORDS else c


def swift_bare(ident: str) -> str:
    return ident.strip("`")


def swift_type(t: Ty, any_type: str) -> str:
    if t.kind == "string":
        return "String"
    if t.kind == "integer":
        return "Int"
    if t.kind == "number":
        return "Double"
    if t.kind == "boolean":
        return "Bool"
    if t.kind == "any":
        return any_type
    if t.kind == "named":
        return t.name
    if t.kind == "array":
        return f"[{swift_type(t.inner, any_type)}]"
    if t.kind == "optional":
        return swift_type(t.inner, any_type)  # optionality is expressed on the field
    raise ValueError(t)


def swift_doc(doc: str, indent: str) -> list[str]:
    return [f"{indent}/// {line}" for line in doc.splitlines() if line.strip()] if doc else []


def emit_swift(schema: dict, model: Model, ns: str, any_type: str | None, schema_path: str, digest: str) -> str:
    own_any = any_type is None
    any_name = "JSON" if own_any else any_type
    o: list[str] = [f"// {h}" for h in header_lines(schema_path, digest)]
    o += ["", "import Foundation", "", f"/// Types and names of {schema.get('title', 'the contract')}.", f"public enum {ns} {{}}", ""]
    methods, server_requests, notifications, errors = catalog(schema)
    o.append(f"extension {ns} {{")
    o.append("    /// Method names (`x-methods`).")
    o.append("    public enum Method {")
    for m in methods:
        o.append(f"        public static let {swift_ident(m)} = {json.dumps(m)}")
    o.append("    }")
    if server_requests:
        o.append("    /// Requests the server sends to the client (`x-server-requests`).")
        o.append("    public enum ServerRequest {")
        for m in server_requests:
            o.append(f"        public static let {swift_ident(m)} = {json.dumps(m)}")
        o.append("    }")
    o.append("    /// Notification names (`x-notifications`).")
    o.append("    public enum Notification {")
    for m in notifications:
        o.append(f"        public static let {swift_ident(m)} = {json.dumps(m)}")
    o.append("    }")
    o.append("    /// Error codes (`x-errors`).")
    o.append("    public enum ErrorCode {")
    for k, v in errors.items():
        o.append(f"        public static let {swift_ident(k.lower())} = {json.dumps(v)}")
    o.append("    }")
    o.append("}")
    o.append("")
    if own_any:
        o += [
            f"extension {ns} {{",
            "    /// Any JSON value (fields the contract leaves open).",
            "    public indirect enum JSON: Codable, Hashable, Sendable {",
            "        case null, bool(Bool), number(Double), string(String), array([JSON]), object([String: JSON])",
            "        public init(from decoder: Decoder) throws {",
            "            let c = try decoder.singleValueContainer()",
            "            if c.decodeNil() { self = .null }",
            "            else if let b = try? c.decode(Bool.self) { self = .bool(b) }",
            "            else if let n = try? c.decode(Double.self) { self = .number(n) }",
            "            else if let s = try? c.decode(String.self) { self = .string(s) }",
            "            else if let a = try? c.decode([JSON].self) { self = .array(a) }",
            "            else { self = .object(try c.decode([String: JSON].self)) }",
            "        }",
            "        public func encode(to encoder: Encoder) throws {",
            "            var c = encoder.singleValueContainer()",
            "            switch self {",
            "            case .null: try c.encodeNil()",
            "            case .bool(let b): try c.encode(b)",
            "            case .number(let n): try c.encode(n)",
            "            case .string(let s): try c.encode(s)",
            "            case .array(let a): try c.encode(a)",
            "            case .object(let o): try c.encode(o)",
            "            }",
            "        }",
            "    }",
            "}",
            "",
        ]
    for name, ty in model.aliases.items():
        o.append(f"extension {ns} {{ public typealias {name} = {swift_type(ty, any_name)} }}")
    if model.aliases:
        o.append("")
    for t in model.types.values():
        o.append(f"extension {ns} {{")
        if isinstance(t, Enum):
            o += swift_doc(t.doc, "    ")
            o.append(f"    public enum {t.name}: Codable, Hashable, Sendable {{")
            cases = []
            seen = set()
            for v in t.values:
                c = swift_ident(v)
                while swift_bare(c) in seen or swift_bare(c) == "unknown":
                    c = swift_ident(swift_bare(c) + "_")
                seen.add(swift_bare(c))
                cases.append((c, v))
            for c, v in cases:
                o.append(f"        case {c}")
            o.append("        /// A value this build does not know (newer peer, same major).")
            o.append("        case unknown(String)")
            o.append("        public init(rawValue: String) {")
            o.append("            switch rawValue {")
            for c, v in cases:
                o.append(f"            case {json.dumps(v)}: self = .{c}")
            o.append("            default: self = .unknown(rawValue)")
            o.append("            }")
            o.append("        }")
            o.append("        public var rawValue: String {")
            o.append("            switch self {")
            for c, v in cases:
                o.append(f"            case .{c}: return {json.dumps(v)}")
            o.append("            case .unknown(let s): return s")
            o.append("            }")
            o.append("        }")
            o.append("        public init(from decoder: Decoder) throws {")
            o.append("            self.init(rawValue: try decoder.singleValueContainer().decode(String.self))")
            o.append("        }")
            o.append("        public func encode(to encoder: Encoder) throws {")
            o.append("            var c = encoder.singleValueContainer()")
            o.append("            try c.encode(rawValue)")
            o.append("        }")
            o.append("    }")
        else:
            o += swift_doc(t.doc, "    ")
            o.append(f"    public struct {t.name}: Codable, Hashable, Sendable {{")
            props = []
            for f in t.fields:
                ident = swift_ident(f.json)
                base = swift_type(f.ty, any_name)
                optional = (not f.required) or f.ty.kind == "optional"
                props.append((f, ident, base + ("?" if optional else ""), optional))
            for f, ident, st, _ in props:
                o += swift_doc(f.doc, "        ")
                o.append(f"        public var {ident}: {st}")
            args = ", ".join(f"{ident}: {st}" + (" = nil" if opt else "") for f, ident, st, opt in props)
            o.append(f"        public init({args}) {{")
            for f, ident, _, _ in props:
                o.append(f"            self.{ident} = {ident}")
            o.append("        }")
            o.append("        enum CodingKeys: String, CodingKey {")
            for f, ident, _, _ in props:
                o.append(f"            case {ident} = {json.dumps(f.json)}")
            o.append("        }")
            if any(f.required and opt for f, _, _, opt in props):
                # Required + nullable must be present: decode(T?.self) throws keyNotFound when absent.
                o.append("        public init(from decoder: Decoder) throws {")
                o.append("            let c = try decoder.container(keyedBy: CodingKeys.self)")
                for f, ident, st, opt in props:
                    if f.required:
                        o.append(f"            self.{ident} = try c.decode({st}.self, forKey: .{ident})")
                    else:
                        o.append(f"            self.{ident} = try c.decodeIfPresent({st[:-1]}.self, forKey: .{ident})")
                o.append("        }")
            # Explicit encode: required-but-nullable fields are written as null, optional ones omitted.
            o.append("        public func encode(to encoder: Encoder) throws {")
            o.append("            var c = encoder.container(keyedBy: CodingKeys.self)")
            for f, ident, _, opt in props:
                if f.required:
                    o.append(f"            try c.encode(self.{ident}, forKey: .{ident})")
                else:
                    o.append(f"            try c.encodeIfPresent(self.{ident}, forKey: .{ident})")
            o.append("        }")
            o.append("    }")
        o.append("}")
        o.append("")
    return "\n".join(o).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Rust over haven-core's crate::json::Value (no serde)
# ---------------------------------------------------------------------------

RUST_KEYWORDS = {
    "as", "break", "const", "continue", "crate", "else", "enum", "extern", "false", "fn", "for", "if", "impl",
    "in", "let", "loop", "match", "mod", "move", "mut", "pub", "ref", "return", "static", "struct", "super",
    "trait", "true", "type", "unsafe", "use", "where", "while", "async", "await", "dyn", "abstract", "become",
    "box", "do", "final", "macro", "override", "priv", "typeof", "unsized", "virtual", "yield", "try",
}


def rust_ident(s: str) -> str:
    n = snake(s)
    if n[0].isdigit():
        n = "v" + n
    if n in ("self", "super", "crate", "Self"):
        n += "_"
    return f"r#{n}" if n in RUST_KEYWORDS else n


def rust_type(t: Ty) -> str:
    return {
        "string": "String", "integer": "i64", "number": "f64", "boolean": "bool", "any": "Value",
    }.get(t.kind) or (
        t.name if t.kind == "named"
        else f"Vec<{rust_type(t.inner)}>" if t.kind == "array"
        else rust_type(t.inner)  # optional: Option<> is added on the field
    )


def rust_dec(t: Ty, v: str, path: str) -> str:
    """Expression decoding &Value `v` into the type, `?`-propagating DecodeError."""
    k = t.kind
    if k == "string":
        return f"de_str({v}, {path})?"
    if k == "integer":
        return f"de_i64({v}, {path})?"
    if k == "number":
        return f"de_f64({v}, {path})?"
    if k == "boolean":
        return f"de_bool({v}, {path})?"
    if k == "any":
        return f"{v}.clone()"
    if k == "named":
        return f"{t.name}::from_json_at({v}, {path})?"
    if k == "array":
        inner = rust_dec(t.inner, "x", "&p")
        return (f"de_arr({v}, {path})?.iter().enumerate().map(|(i, x)| {{ let p = format!(\"{{}}[{{}}]\", {path}, i); "
                f"Ok({inner}) }}).collect::<Result<Vec<_>, DecodeError>>()?")
    if k == "optional":
        return rust_dec(t.inner, v, path)
    raise ValueError(t)


def rust_enc(t: Ty, x: str) -> str:
    """Expression encoding reference `x` (&T) to Value."""
    k = t.kind
    if k == "string":
        return f"Value::Str({x}.clone())"
    if k == "integer":
        return f"Value::Num(*{x} as f64)"
    if k == "number":
        return f"Value::Num(*{x})"
    if k == "boolean":
        return f"Value::Bool(*{x})"
    if k == "any":
        return f"{x}.clone()"
    if k == "named":
        return f"{x}.to_json()"
    if k == "array":
        return f"Value::Arr({x}.iter().map(|y| {rust_enc(t.inner, 'y')}).collect())"
    if k == "optional":
        return rust_enc(t.inner, x)
    raise ValueError(t)


RUST_PRELUDE = r'''
use crate::json::Value;

/// Where and why a value did not match the contract shape.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DecodeError {
    pub path: String,
    pub msg: &'static str,
}

impl core::fmt::Display for DecodeError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        write!(f, "{}: {}", self.path, self.msg)
    }
}

fn err(path: &str, msg: &'static str) -> DecodeError {
    DecodeError { path: path.to_string(), msg }
}

fn de_obj<'a>(v: &'a Value, path: &str) -> Result<&'a [(String, Value)], DecodeError> {
    match v {
        Value::Obj(o) => Ok(o),
        _ => Err(err(path, "expected object")),
    }
}

fn de_str(v: &Value, path: &str) -> Result<String, DecodeError> {
    v.as_str().map(str::to_string).ok_or_else(|| err(path, "expected string"))
}

fn de_bool(v: &Value, path: &str) -> Result<bool, DecodeError> {
    v.as_bool().ok_or_else(|| err(path, "expected boolean"))
}

fn de_f64(v: &Value, path: &str) -> Result<f64, DecodeError> {
    v.as_f64().ok_or_else(|| err(path, "expected number"))
}

fn de_i64(v: &Value, path: &str) -> Result<i64, DecodeError> {
    let n = de_f64(v, path)?;
    // 2^53: beyond it an f64 no longer holds every integer exactly.
    if n.fract() != 0.0 || n.abs() > 9_007_199_254_740_992.0 {
        return Err(err(path, "expected integer"));
    }
    Ok(n as i64)
}

fn de_arr<'a>(v: &'a Value, path: &str) -> Result<&'a [Value], DecodeError> {
    v.as_arr().ok_or_else(|| err(path, "expected array"))
}

fn field<'a>(o: &'a [(String, Value)], key: &str) -> Option<&'a Value> {
    o.iter().find(|(k, _)| k == key).map(|(_, v)| v)
}

/// Present and not null.
fn some<'a>(o: &'a [(String, Value)], key: &str) -> Option<&'a Value> {
    field(o, key).filter(|v| !matches!(v, Value::Null))
}
'''


def emit_rust(schema: dict, model: Model, schema_path: str, digest: str) -> str:
    o: list[str] = [f"//! {h}" for h in header_lines(schema_path, digest)]
    o.append("//! Decoders ignore unknown keys (newer minor on the other side); value rules")
    o.append("//! (lengths, patterns, ranges) are not checked here.")
    o.append("#![allow(dead_code, unused_variables, clippy::all)]")
    o.append(RUST_PRELUDE.rstrip())
    o.append("")
    methods, server_requests, notifications, errors = catalog(schema)
    o.append("/// Method names (`x-methods`).")
    o.append("pub mod method {")
    for m in methods:
        o.append(f"    pub const {snake(m).upper()}: &str = {json.dumps(m)};")
    o.append("}")
    if server_requests:
        o.append("")
        o.append("/// Requests the server sends to the client (`x-server-requests`).")
        o.append("pub mod server_request {")
        for m in server_requests:
            o.append(f"    pub const {snake(m).upper()}: &str = {json.dumps(m)};")
        o.append("}")
    o.append("")
    o.append("/// Notification names (`x-notifications`).")
    o.append("pub mod notification {")
    for m in notifications:
        o.append(f"    pub const {snake(m).upper()}: &str = {json.dumps(m)};")
    o.append("}")
    o.append("")
    o.append("/// Error codes (`x-errors`).")
    o.append("pub mod error_code {")
    for k, v in errors.items():
        if isinstance(v, int):
            o.append(f"    pub const {snake(k).upper()}: i64 = {v};")
        else:
            o.append(f"    pub const {snake(k).upper()}: &str = {json.dumps(v)};")
    o.append("}")
    o.append("")
    for name, ty in model.aliases.items():
        o.append(f"pub type {name} = {rust_type(ty)};")
    if model.aliases:
        o.append("")
    for t in model.types.values():
        for line in (t.doc.splitlines() if t.doc else []):
            if line.strip():
                o.append(f"/// {line}")
        if isinstance(t, Enum):
            variants = []
            seen = set()
            for v in t.values:
                vn = pascal(v)
                if vn[0].isdigit():
                    vn = "V" + vn
                while vn in seen or vn == "Unknown":
                    vn += "_"
                seen.add(vn)
                variants.append((vn, v))
            o.append("#[derive(Debug, Clone, PartialEq, Eq)]")
            o.append(f"pub enum {t.name} {{")
            for vn, v in variants:
                o.append(f"    {vn},")
            o.append("    /// A value this build does not know (newer peer, same major).")
            o.append("    Unknown(String),")
            o.append("}")
            o.append("")
            o.append(f"impl {t.name} {{")
            o.append("    pub fn as_str(&self) -> &str {")
            o.append("        match self {")
            for vn, v in variants:
                o.append(f"            Self::{vn} => {json.dumps(v)},")
            o.append("            Self::Unknown(s) => s,")
            o.append("        }")
            o.append("    }")
            o.append("    pub fn parse(s: &str) -> Self {")
            o.append("        match s {")
            for vn, v in variants:
                o.append(f"            {json.dumps(v)} => Self::{vn},")
            o.append("            other => Self::Unknown(other.to_string()),")
            o.append("        }")
            o.append("    }")
            o.append("    pub fn from_json(v: &Value) -> Result<Self, DecodeError> {")
            o.append(f"        Self::from_json_at(v, {json.dumps(t.name)})")
            o.append("    }")
            o.append("    pub fn from_json_at(v: &Value, path: &str) -> Result<Self, DecodeError> {")
            o.append("        Ok(Self::parse(&de_str(v, path)?))")
            o.append("    }")
            o.append("    pub fn to_json(&self) -> Value {")
            o.append("        Value::Str(self.as_str().to_string())")
            o.append("    }")
            o.append("}")
        else:
            o.append("#[derive(Debug, Clone, PartialEq)]")
            o.append(f"pub struct {t.name} {{")
            for f in t.fields:
                optional = (not f.required) or f.ty.kind == "optional"
                rt = rust_type(f.ty)
                for line in (f.doc.splitlines() if f.doc else []):
                    if line.strip():
                        o.append(f"    /// {line}")
                o.append(f"    pub {rust_ident(f.json)}: {'Option<' + rt + '>' if optional else rt},")
            o.append("}")
            o.append("")
            o.append(f"impl {t.name} {{")
            o.append("    pub fn from_json(v: &Value) -> Result<Self, DecodeError> {")
            o.append(f"        Self::from_json_at(v, {json.dumps(t.name)})")
            o.append("    }")
            o.append("    pub fn from_json_at(v: &Value, path: &str) -> Result<Self, DecodeError> {")
            o.append("        let o = de_obj(v, path)?;")
            o.append("        Ok(Self {")
            for f in t.fields:
                ident = rust_ident(f.json)
                optional = (not f.required) or f.ty.kind == "optional"
                p = f"&format!(\"{{}}.{f.json}\", path)"
                if optional and f.required:  # required + nullable: present, may be null
                    dec = rust_dec(f.ty, "x", "&p")
                    o.append(f"            {ident}: {{")
                    o.append(f"                let p = format!(\"{{}}.{f.json}\", path);")
                    o.append(f"                let x = field(o, {json.dumps(f.json)}).ok_or_else(|| err(&p, \"required\"))?;")
                    o.append(f"                if matches!(x, Value::Null) {{ None }} else {{ Some({dec}) }}")
                    o.append("            },")
                elif optional:
                    dec = rust_dec(f.ty, "x", "&p")
                    o.append(f"            {ident}: match some(o, {json.dumps(f.json)}) {{")
                    o.append(f"                Some(x) => {{ let p = format!(\"{{}}.{f.json}\", path); Some({dec}) }}")
                    o.append("                None => None,")
                    o.append("            },")
                else:
                    dec = rust_dec(f.ty, "x", "&p")
                    o.append(f"            {ident}: {{")
                    o.append(f"                let p = format!(\"{{}}.{f.json}\", path);")
                    o.append(f"                let x = field(o, {json.dumps(f.json)}).ok_or_else(|| err(&p, \"required\"))?;")
                    o.append(f"                {dec}")
                    o.append("            },")
                _ = p
            o.append("        })")
            o.append("    }")
            o.append("    pub fn to_json(&self) -> Value {")
            o.append("        let mut m: Vec<(String, Value)> = Vec::new();")
            for f in t.fields:
                ident = rust_ident(f.json)
                optional = (not f.required) or f.ty.kind == "optional"
                if optional and f.required:  # required + nullable: write null
                    o.append(f"        m.push(({json.dumps(f.json)}.to_string(), match &self.{ident} {{ Some(x) => {rust_enc(f.ty, 'x')}, None => Value::Null }}));")
                elif optional:
                    o.append(f"        if let Some(x) = &self.{ident} {{ m.push(({json.dumps(f.json)}.to_string(), {rust_enc(f.ty, 'x')})); }}")
                else:
                    o.append(f"        m.push(({json.dumps(f.json)}.to_string(), {rust_enc(f.ty, '(&self.' + ident + ')')}));")
            o.append("        Value::Obj(m)")
            o.append("    }")
            o.append("}")
        o.append("")
    return "\n".join(o).rstrip() + "\n"


# ---------------------------------------------------------------------------
# TypeBox (TypeScript): JSON of each schema equals the contract's $defs.
# ---------------------------------------------------------------------------


def ts_lit(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def ts_opts(node: dict, skip: set[str]) -> str:
    rest = {k: v for k, v in node.items() if k not in skip}
    if not rest:
        return ""
    return ", ".join(f"{json.dumps(k) if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', k) else k}: {ts_lit(v)}" for k, v in rest.items())


def tb(node, defs: dict) -> str:
    """TypeBox expression whose JSON Schema equals `node` (with $ref inlined by const reference)."""
    if not isinstance(node, dict) or not node:
        return "Type.Unknown()"
    if "$ref" in node:
        name = node["$ref"].rsplit("/", 1)[-1]
        extra = {k: v for k, v in node.items() if k != "$ref"}
        if not extra:
            return name
        return f"Type.Unsafe<Static<typeof {name}>>({{ ...{name}, {ts_opts(extra, set())} }})"
    def wrap(call: str, inner: str, skip: set[str]) -> str:
        opts = ts_opts(node, skip)
        if inner and opts:
            return f"{call}({inner}, {{ {opts} }})"
        if inner:
            return f"{call}({inner})"
        return f"{call}({{ {opts} }})" if opts else f"{call}()"
    t = node.get("type")
    if isinstance(t, list):  # ["string", "null"]: TypeBox has no exact form
        return f"Type.Unsafe<unknown>({ts_lit(node)})"
    if t is None and isinstance(node.get("enum"), list):
        return wrap("Type.Enum", ts_lit(node["enum"]), {"enum"})
    if t is None and "const" in node:
        # TypeBox Literal would add "type"; keep the node exactly as authored.
        return f"Type.Unsafe<{ts_lit(node['const'])}>({ts_lit(node)})"
    if "anyOf" in node and t is None:
        return wrap("Type.Union", "[" + ", ".join(tb(a, defs) for a in node["anyOf"]) + "]", {"anyOf"})
    if "const" in node and t in ("string", "number", "integer", "boolean"):
        return wrap("Type.Literal", ts_lit(node["const"]), {"const", "type"})
    if t == "object":
        req = set(node.get("required", []))
        props = []
        for k, sub in node.get("properties", {}).items():
            e = tb(sub, defs)
            props.append(f"{json.dumps(k) if not re.match(r'^[A-Za-z_$][A-Za-z0-9_$]*$', k) else k}: {e if k in req else 'Type.Optional(' + e + ')'}")
        body = "{ " + ", ".join(props) + " }" if props else "{}"
        # Type.Object writes "required" only when a property is required; an authored
        # empty list is passed through as an option so the JSON stays identical.
        return wrap("Type.Object", body, {"type", "properties"} | ({"required"} if node.get("required") != [] else set()))
    if t == "array":
        return wrap("Type.Array", tb(node.get("items", {}), defs), {"type", "items"})
    simple = {"string": "Type.String", "integer": "Type.Integer", "number": "Type.Number", "boolean": "Type.Boolean", "null": "Type.Null"}
    if t in simple:
        return wrap(simple[t], "", {"type"})
    if set(node) <= {"description"}:
        return wrap("Type.Unknown", "", set())
    return f"Type.Unsafe<unknown>({ts_lit(node)})"  # anything else: exact JSON, open static type


def emit_typebox(schema: dict, schema_path: str, digest: str) -> str:
    defs = schema.get("$defs", {})
    # Emit referenced defs first ($ref becomes a const reference).
    order: list[str] = []

    def refs(n):
        if isinstance(n, dict):
            if "$ref" in n:
                yield n["$ref"].rsplit("/", 1)[-1]
            for v in n.values():
                yield from refs(v)
        elif isinstance(n, list):
            for x in n:
                yield from refs(x)

    def visit(name, stack=()):
        if name in order:
            return
        if name in stack:
            raise ValueError(f"typebox: recursive $ref {name}")
        for r in refs(defs[name]):
            visit(r, stack + (name,))
        order.append(name)

    for name in defs:
        visit(name)
    o = [f"// {h}" for h in header_lines(schema_path, digest)]
    o += ["/* eslint-disable */", "import Type from \"typebox\";", "", "type Static<T extends Type.TSchema> = Type.Static<T>;", ""]
    for name in order:
        o.append(f"export const {name} = {tb(defs[name], defs)};")
        o.append(f"export type {name} = Static<typeof {name}>;")
        o.append("")
    o.append("/** Every $def by name; JSON.stringify of each equals the hub schema's $defs entry. */")
    o.append("export const DEFS = { " + ", ".join(defs.keys()) + " } as const;")
    o.append("")
    methods = schema.get("x-methods", {})
    o.append("/** `x-methods` catalog as authored in the hub. */")
    o.append("export const METHODS = " + json.dumps(methods, ensure_ascii=False, indent=2) + " as const;")
    o.append("")
    if "x-server-requests" in schema:
        o.append("export const SERVER_REQUESTS = " + json.dumps(schema["x-server-requests"], ensure_ascii=False, indent=2) + " as const;")
        o.append("")
    o.append("export const NOTIFICATIONS = " + json.dumps(schema.get("x-notifications", {}), ensure_ascii=False, indent=2) + " as const;")
    o.append("")
    o.append("export const ERRORS = " + json.dumps(schema.get("x-errors", {}), ensure_ascii=False, indent=2) + " as const;")
    return "\n".join(o).rstrip() + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def generate(schema_file: Path, lang: str, ns: str | None, any_type: str | None, label: str | None) -> str:
    raw = schema_file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    schema = json.loads(raw)
    path = label or schema_file.as_posix()
    if lang == "typebox":
        return emit_typebox(schema, path, digest)
    model = Builder(schema).build()
    if lang == "swift":
        return emit_swift(schema, model, ns or "Contract", any_type, path, digest)
    if lang == "rust-haven":
        return emit_rust(schema, model, path, digest)
    raise SystemExit(f"unknown --lang {lang}")


def write_or_check(text: str, out: Path, check: bool) -> int:
    if check:
        cur = out.read_text(encoding="utf-8") if out.exists() else None
        if cur != text:
            print(f"DRIFT {out}: generated code differs; run gen_contracts.py gen and commit", file=sys.stderr)
            return 1
        print(f"ok {out}")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("gen", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--schema", required=True, type=Path, help="vendored schema file")
        p.add_argument("--lang", required=True, choices=["swift", "rust-haven", "typebox"])
        p.add_argument("--out", required=True, type=Path, help="generated file")
        p.add_argument("--namespace", help="Swift namespace enum, e.g. HavenV1")
        p.add_argument("--swift-any", help="existing Swift type for open JSON (Codable, Hashable, Sendable)")
        p.add_argument("--label", help="schema path written in the header (default: --schema)")
        if name == "gen":
            p.add_argument("--check", action="store_true", help="fail if --out differs instead of writing")
        else:
            p.add_argument("--hub", required=True, type=Path, help="checkout of mySlyy/.github at the pinned ref")
            p.add_argument("--contract", required=True, help="compat/matrix.toml key, e.g. haven-v1")
    a = ap.parse_args(argv)
    text = generate(a.schema, a.lang, a.namespace, a.swift_any, a.label)
    if a.cmd == "gen":
        return write_or_check(text, a.out, a.check)
    matrix = tomllib.loads((a.hub / "compat" / "matrix.toml").read_text(encoding="utf-8"))
    pin = matrix.get("contracts", {}).get(a.contract, {}).get("sha256")
    got = hashlib.sha256(a.schema.read_bytes()).hexdigest()
    if pin != got:
        print(f"PIN {a.schema}: sha256 {got} != hub pin {pin} for {a.contract}; re-vendor from the hub", file=sys.stderr)
        return 1
    print(f"ok {a.schema} = hub {a.contract}")
    return write_or_check(text, a.out, check=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
