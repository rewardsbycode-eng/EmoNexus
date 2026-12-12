/* EmoNexus Engine — Python semantics runtime for translated programs.
 * Apache-2.0. A product of MathSphere Nexus.
 * Python ints are JS BigInt (exact, unbounded); None is null; dict is Map. */
"use strict";
class PyError extends Error {}
function __none(x) { return x === null || x === undefined; }
function __bool(x) {
  if (__none(x)) return false;
  if (typeof x === "boolean") return x;
  if (typeof x === "bigint") return x !== 0n;
  if (typeof x === "string" || Array.isArray(x)) return x.length > 0;
  if (x instanceof Map) return x.size > 0;
  return true;
}
function __reprStr(s) {
  const q = s.includes("'") && !s.includes('"') ? '"' : "'";
  let o = q;
  for (const ch of s) {
    const c = ch.codePointAt(0);
    if (ch === "\\") o += "\\\\";
    else if (ch === q) o += "\\" + q;
    else if (ch === "\n") o += "\\n";
    else if (ch === "\t") o += "\\t";
    else if (ch === "\r") o += "\\r";
    else if (c < 0x20 || c === 0x7f) o += "\\x" + c.toString(16).padStart(2, "0");
    else o += ch;
  }
  return o + q;
}
function __repr(x) {
  if (typeof x === "string") return __reprStr(x);
  if (Array.isArray(x)) return "[" + x.map(__repr).join(", ") + "]";
  if (x instanceof Map) return "{" + [...x].map(([k, v]) => __repr(k) + ": " + __repr(v)).join(", ") + "}";
  return __str(x);
}
function __str(x) {
  if (__none(x)) return "None";
  if (x === true) return "True";
  if (x === false) return "False";
  if (typeof x === "bigint") return x.toString();
  if (typeof x === "string") return x;
  if (typeof x === "function") return "<function " + x.name + ">";
  return __repr(x);
}
function __print(...a) { process.stdout.write(a.map(__str).join(" ") + "\n"); }
function __int(x) {
  if (typeof x === "bigint") return x;
  if (typeof x === "boolean") return x ? 1n : 0n;
  if (typeof x === "string" && /^\s*[-+]?\d+(_\d+)*\s*$/.test(x)) return BigInt(x.trim().replace(/_/g, ""));
  throw new PyError("ValueError: invalid literal for int(): " + __repr(x));
}
function __len(x) {
  if (typeof x === "string") return BigInt([...x].length);
  if (Array.isArray(x)) return BigInt(x.length);
  if (x instanceof Map) return BigInt(x.size);
  throw new PyError("TypeError: object has no len()");
}
function __eq(a, b) {
  if (typeof a === "boolean" && typeof b === "bigint") return BigInt(a) === b;
  if (typeof b === "boolean" && typeof a === "bigint") return a === BigInt(b);
  if (__none(a) || __none(b)) return __none(a) && __none(b);
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => __eq(v, b[i]));
  if (a instanceof Map && b instanceof Map) return a.size === b.size && [...a].every(([k, v]) => b.has(k) && __eq(v, b.get(k)));
  return a === b;
}
function __lt(a, b) {
  if (Array.isArray(a) && Array.isArray(b)) {
    for (let i = 0; i < Math.min(a.length, b.length); i++) if (!__eq(a[i], b[i])) return __lt(a[i], b[i]);
    return a.length < b.length;
  }
  if (typeof a !== typeof b && !(typeof a === "bigint" && typeof b === "boolean") && !(typeof b === "bigint" && typeof a === "boolean"))
    throw new PyError("TypeError: '<' not supported between these types");
  return a < b;
}
function __cmp(op, a, b) {
  switch (op) {
    case "==": return __eq(a, b);
    case "!=": return !__eq(a, b);
    case "<": return __lt(a, b);
    case ">": return __lt(b, a);
    case "<=": return !__lt(b, a);
    case ">=": return !__lt(a, b);
    case "in": return __in(a, b);
    case "not in": return !__in(a, b);
    case "is": return (__none(a) && __none(b)) || a === b;
    case "is not": return !((__none(a) && __none(b)) || a === b);
  }
}
function __in(x, c) {
  if (typeof c === "string") return c.includes(x);
  if (Array.isArray(c)) return c.some((v) => __eq(v, x));
  if (c instanceof Map) return c.has(x);
  throw new PyError("TypeError: argument is not iterable");
}
function __num(x) { if (typeof x === "boolean") return x ? 1n : 0n; return x; }
function __add(a, b) {
  if (Array.isArray(a) && Array.isArray(b)) return a.concat(b);
  if (typeof a === "string" && typeof b === "string") return a + b;
  a = __num(a); b = __num(b);
  if (typeof a === "bigint" && typeof b === "bigint") return a + b;
  throw new PyError("TypeError: unsupported operand type(s) for +");
}
function __sub(a, b) { return __num(a) - __num(b); }
function __mul(a, b) {
  if (typeof a === "bigint" && (typeof b === "string" || Array.isArray(b))) [a, b] = [b, a];
  if (typeof a === "string") return b > 0n ? a.repeat(Number(b)) : "";
  if (Array.isArray(a)) { let o = []; for (let i = 0n; i < b; i++) o = o.concat(a); return o; }
  return __num(a) * __num(b);
}
function __floordiv(a, b) {
  a = __num(a); b = __num(b);
  if (b === 0n) throw new PyError("ZeroDivisionError: integer division or modulo by zero");
  const q = a / b;
  return (a % b !== 0n && ((a < 0n) !== (b < 0n))) ? q - 1n : q;
}
function __mod(a, b) {
  if (typeof a === "string") throw new PyError("TypeError: % formatting is not in the supported subset");
  a = __num(a); b = __num(b);
  if (b === 0n) throw new PyError("ZeroDivisionError: integer division or modulo by zero");
  const r = a % b;
  return r !== 0n && ((r < 0n) !== (b < 0n)) ? r + b : r;
}
function __pow(a, b) {
  a = __num(a); b = __num(b);
  if (b < 0n) throw new PyError("ValueError: negative powers give floats, which are outside the subset");
  return a ** b;
}
function __neg(a) { return -__num(a); }
function __idx(seq, i) {
  const n = BigInt(typeof seq === "string" ? [...seq].length : seq.length);
  i = __num(i);
  if (i < 0n) i += n;
  if (i < 0n || i >= n) throw new PyError("IndexError: index out of range");
  return Number(i);
}
function __getitem(c, k) {
  if (c instanceof Map) { if (!c.has(k)) throw new PyError("KeyError: " + __repr(k)); return c.get(k); }
  if (typeof c === "string") return [...c][__idx(c, k)];
  if (Array.isArray(c)) return c[__idx(c, k)];
  throw new PyError("TypeError: object is not subscriptable");
}
function __setitem(c, k, v) {
  if (c instanceof Map) c.set(k, v);
  else if (Array.isArray(c)) c[__idx(c, k)] = v;
  else throw new PyError("TypeError: object does not support item assignment");
}
function __slice(c, lo, hi) {
  const arr = typeof c === "string" ? [...c] : c;
  const n = BigInt(arr.length);
  const fix = (v, d) => { if (__none(v)) return d; v = __num(v); if (v < 0n) v += n; return v < 0n ? 0n : v > n ? n : v; };
  const a = Number(fix(lo, 0n)), b = Number(fix(hi, n));
  const out = arr.slice(a, Math.max(a, b));
  return typeof c === "string" ? out.join("") : out;
}
function* __range(a, b, s) {
  if (b === undefined) { b = a; a = 0n; }
  s = s === undefined ? 1n : s;
  if (s === 0n) throw new PyError("ValueError: range() arg 3 must not be zero");
  if (s > 0n) for (let i = a; i < b; i += s) yield i;
  else for (let i = a; i > b; i += s) yield i;
}
function __iter(x) {
  if (typeof x === "string") return [...x];
  if (x instanceof Map) return [...x.keys()];
  return x;
}
function __method(o, name, args) {
  if (Array.isArray(o)) {
    if (name === "append") { o.push(args[0]); return null; }
    if (name === "extend") { for (const v of __iter(args[0])) o.push(v); return null; }
    if (name === "pop") { const i = args.length ? __idx(o, args[0]) : __idx(o, -1n); return o.splice(i, 1)[0]; }
    if (name === "insert") { let i = __num(args[0]); const n = BigInt(o.length); if (i < 0n) i += n; i = i < 0n ? 0n : i > n ? n : i; o.splice(Number(i), 0, args[1]); return null; }
    if (name === "index") { const i = o.findIndex((v) => __eq(v, args[0])); if (i < 0) throw new PyError("ValueError: not in list"); return BigInt(i); }
    if (name === "count") return BigInt(o.filter((v) => __eq(v, args[0])).length);
    if (name === "reverse") { o.reverse(); return null; }
  }
  if (typeof o === "string") {
    if (name === "upper") return o.toUpperCase();
    if (name === "lower") return o.toLowerCase();
    if (name === "strip") return o.trim();
    if (name === "startswith") return o.startsWith(args[0]);
    if (name === "endswith") return o.endsWith(args[0]);
    if (name === "replace") return o.split(args[0]).join(args[1]);
    if (name === "split") return args.length && !__none(args[0]) ? o.split(args[0]) : o.split(/\s+/).filter((s) => s);
    if (name === "join") return [...__iter(args[0])].map((s) => { if (typeof s !== "string") throw new PyError("TypeError: join needs str"); return s; }).join(o);
  }
  if (o instanceof Map) {
    if (name === "get") return o.has(args[0]) ? o.get(args[0]) : (args.length > 1 ? args[1] : null);
    if (name === "keys") return [...o.keys()];
    if (name === "values") return [...o.values()];
    if (name === "items") return [...o].map(([k, v]) => [k, v]);
  }
  throw new PyError("AttributeError: method " + name + " is outside the supported subset for this type");
}
function __max(...a) { const xs = a.length === 1 ? [...__iter(a[0])] : a; if (!xs.length) throw new PyError("ValueError: max() arg is an empty sequence"); return xs.reduce((m, v) => (__lt(m, v) ? v : m)); }
function __min(...a) { const xs = a.length === 1 ? [...__iter(a[0])] : a; if (!xs.length) throw new PyError("ValueError: min() arg is an empty sequence"); return xs.reduce((m, v) => (__lt(v, m) ? v : m)); }
function __abs(x) { x = __num(x); return x < 0n ? -x : x; }
function __sum(xs) { let s = 0n; for (const v of __iter(xs)) s = __add(s, v); return s; }
function __sorted(xs) { return [...__iter(xs)].sort((a, b) => (__lt(a, b) ? -1 : __lt(b, a) ? 1 : 0)); }
function __list(xs) { return xs === undefined ? [] : [...__iter(xs)]; }
function __run(main) {
  try { main(); }
  catch (e) {
    if (e instanceof PyError) { process.stderr.write(e.message + "\n"); process.exitCode = 1; }
    else throw e;
  }
}
