"""The Engine — program road: Python to JavaScript (Node), behaviour proven.

Deterministic: a fixed AST-to-JS translation, no AI. The same source always
gives the same output, byte for byte.

The supported subset (anything else is refused by name and line, never
guessed): integers (exact, as JS BigInt), strings, booleans, None, lists,
dicts; def / return / if / elif / else / while / for (over range, lists,
strings, dict keys) / break / continue / pass; assignment, augmented
assignment, subscripts and slices; arithmetic (+ - * // % **), comparisons
(chained too), and / or / not; f-strings without format specs; print, len,
range, str, int, abs, min, max, sum, sorted, list, and the common list /
str / dict methods. Not supported: floats and `/`, classes, imports,
exceptions (try / raise), comprehensions, lambdas, generators, with,
global / nonlocal, keyword arguments, default arguments, *args.

The proof (spec, component 15: "a translated program keeps its behaviour
only where verification proves it"): the source runs under Python and the
translation runs under Node; their standard output and exit status must be
identical, or the translation is refused. That proves behaviour for that run
(programs here take no input), and says so; it is not a claim about inputs
that were never run.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from .canon import sha256_text
from .errors import Refusal

_HERE = os.path.join(os.path.dirname(__file__), "web")
BUILTINS = {"print": "__print", "len": "__len", "str": "__str", "int": "__int", "abs": "__abs", "min": "__min",
            "max": "__max", "sum": "__sum", "sorted": "__sorted", "list": "__list", "repr": "__repr", "bool": "__bool"}
JS_RESERVED = {"break", "case", "catch", "class", "const", "continue", "debugger", "default", "delete", "do", "else",
               "export", "extends", "finally", "for", "function", "if", "import", "in", "instanceof", "new", "return",
               "super", "switch", "this", "throw", "try", "typeof", "var", "void", "while", "with", "yield", "let",
               "static", "enum", "await", "implements", "package", "protected", "interface", "private", "public",
               "arguments", "eval", "undefined", "NaN", "Infinity", "process", "require", "module", "console"}
CMP = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in",
       ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not"}
BIN = {ast.Add: "__add", ast.Sub: "__sub", ast.Mult: "__mul", ast.FloorDiv: "__floordiv", ast.Mod: "__mod",
       ast.Pow: "__pow"}


def runtime_js() -> str:
    with open(os.path.join(_HERE, "py_runtime.js"), encoding="utf-8") as f:
        return f.read()


class _T:
    def __init__(self):
        self.out, self.depth, self.funcs, self.tmp = [], 0, set(), 0

    def refuse(self, node, what):
        raise Refusal("UNSUPPORTED_CONSTRUCT", f"line {getattr(node, 'lineno', '?')}: {what}")

    def name(self, n, node):
        if n.startswith("__") or n in JS_RESERVED:
            self.refuse(node, f"the name {n!r} is reserved in the translation")
        return n

    def emit(self, line):
        self.out.append("  " * self.depth + line)

    # ---------------------------------------------------------- expressions
    def expr(self, e):
        if isinstance(e, ast.Constant):
            v = e.value
            if v is None:
                return "null"
            if isinstance(v, bool):
                return "true" if v else "false"
            if isinstance(v, int):
                return f"{v}n"
            if isinstance(v, str):
                return json.dumps(v)
            self.refuse(e, f"{type(v).__name__} literal (floats are outside the subset)")
        if isinstance(e, ast.Name):
            return self.name(e.id, e)
        if isinstance(e, ast.List):
            return "[" + ", ".join(self.expr(x) for x in e.elts) + "]"
        if isinstance(e, ast.Tuple):
            self.refuse(e, "tuples")
        if isinstance(e, ast.Dict):
            if any(k is None for k in e.keys):
                self.refuse(e, "dict unpacking")
            return "new Map([" + ", ".join(f"[{self.expr(k)}, {self.expr(v)}]" for k, v in zip(e.keys, e.values)) + "])"
        if isinstance(e, ast.BinOp):
            if type(e.op) not in BIN:
                self.refuse(e, f"the {type(e.op).__name__} operator" + (" (`/` gives floats)" if isinstance(e.op, ast.Div) else ""))
            return f"{BIN[type(e.op)]}({self.expr(e.left)}, {self.expr(e.right)})"
        if isinstance(e, ast.UnaryOp):
            if isinstance(e.op, ast.Not):
                return f"!__bool({self.expr(e.operand)})"
            if isinstance(e.op, ast.USub):
                return f"__neg({self.expr(e.operand)})"
            if isinstance(e.op, ast.UAdd):
                return f"__num({self.expr(e.operand)})"
            self.refuse(e, "the ~ operator")
        if isinstance(e, ast.BoolOp):
            # Python returns the deciding operand itself, not a boolean.
            vals = [self.expr(v) for v in e.values]
            acc = vals[-1]
            for v in reversed(vals[:-1]):
                self.tmp += 1
                t = f"__t{self.tmp}"
                acc = (f"((({t}) => __bool({t}) ? {acc} : {t})({v}))" if isinstance(e.op, ast.And)
                       else f"((({t}) => __bool({t}) ? {t} : {acc})({v}))")
            return acc
        if isinstance(e, ast.Compare):
            if len(e.ops) == 1:
                return f'__cmp("{CMP[type(e.ops[0])]}", {self.expr(e.left)}, {self.expr(e.comparators[0])})'
            # chained: a < b < c, each operand evaluated once
            self.tmp += 1
            names = [f"__c{self.tmp}_{i}" for i in range(len(e.comparators) + 1)]
            parts, vals = [], [self.expr(e.left)] + [self.expr(c) for c in e.comparators]
            for i, op in enumerate(e.ops):
                parts.append(f'__cmp("{CMP[type(op)]}", {names[i]}, ({names[i + 1]} = {vals[i + 1]}))')
            return f"((({names[0]}, {', '.join(names[1:])}) => {' && '.join(parts)})({vals[0]}))"
        if isinstance(e, ast.Subscript):
            if isinstance(e.slice, ast.Slice):
                if e.slice.step is not None:
                    self.refuse(e, "slice steps")
                lo = self.expr(e.slice.lower) if e.slice.lower else "null"
                hi = self.expr(e.slice.upper) if e.slice.upper else "null"
                return f"__slice({self.expr(e.value)}, {lo}, {hi})"
            return f"__getitem({self.expr(e.value)}, {self.expr(e.slice)})"
        if isinstance(e, ast.JoinedStr):
            parts = []
            for v in e.values:
                if isinstance(v, ast.Constant):
                    parts.append(json.dumps(v.value))
                elif isinstance(v, ast.FormattedValue):
                    if v.format_spec is not None:
                        self.refuse(v, "f-string format specs")
                    conv = "__repr" if v.conversion == ord("r") else "__str"
                    parts.append(f"{conv}({self.expr(v.value)})")
            return "(" + " + ".join(parts or ['""']) + ")"
        if isinstance(e, ast.IfExp):
            return f"(__bool({self.expr(e.test)}) ? {self.expr(e.body)} : {self.expr(e.orelse)})"
        if isinstance(e, ast.Call):
            if e.keywords or any(isinstance(a, ast.Starred) for a in e.args):
                self.refuse(e, "keyword or star arguments")
            args = [self.expr(a) for a in e.args]
            if isinstance(e.func, ast.Attribute):
                return f'__method({self.expr(e.func.value)}, {json.dumps(e.func.attr)}, [{", ".join(args)}])'
            if isinstance(e.func, ast.Name):
                f = e.func.id
                if f == "range":
                    return f"[...__range({', '.join(args)})]"
                if f in BUILTINS and f not in self.funcs:
                    return f"{BUILTINS[f]}({', '.join(args)})"
                return f"{self.name(f, e)}({', '.join(args)})"
            self.refuse(e, "calling a computed function")
        self.refuse(e, f"{type(e).__name__} expressions")

    def target(self, t, value_js):
        if isinstance(t, ast.Name):
            return f"{self.name(t.id, t)} = {value_js};"
        if isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
            return f"__setitem({self.expr(t.value)}, {self.expr(t.slice)}, {value_js});"
        self.refuse(t, f"assigning to {type(t).__name__}")

    # ---------------------------------------------------------- statements
    def assigned_names(self, body):
        names = []
        for node in body:
            for n in ast.walk(node):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)) and n not in body:
                    continue
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id not in names:
                    names.append(n.id)
        return names

    def block(self, body):
        for s in body:
            self.stmt(s)

    def stmt(self, s):
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                return   # docstring
            self.emit(self.expr(s.value) + ";")
        elif isinstance(s, ast.Assign):
            if len(s.targets) != 1:
                self.refuse(s, "chained assignment")
            self.emit(self.target(s.targets[0], self.expr(s.value)))
        elif isinstance(s, ast.AugAssign):
            if type(s.op) not in BIN:
                self.refuse(s, f"augmented {type(s.op).__name__}")
            t = s.target
            if isinstance(t, ast.Name):
                self.emit(f"{self.name(t.id, t)} = {BIN[type(s.op)]}({t.id}, {self.expr(s.value)});")
            elif isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
                self.tmp += 1
                c, k = f"__a{self.tmp}", f"__k{self.tmp}"
                self.emit(f"{{ const {c} = {self.expr(t.value)}, {k} = {self.expr(t.slice)}; "
                          f"__setitem({c}, {k}, {BIN[type(s.op)]}(__getitem({c}, {k}), {self.expr(s.value)})); }}")
            else:
                self.refuse(s, "augmented assignment target")
        elif isinstance(s, ast.If):
            self.emit(f"if (__bool({self.expr(s.test)})) {{")
            self.depth += 1; self.block(s.body); self.depth -= 1
            if s.orelse:
                self.emit("} else {")
                self.depth += 1; self.block(s.orelse); self.depth -= 1
            self.emit("}")
        elif isinstance(s, ast.While):
            if s.orelse:
                self.refuse(s, "while ... else")
            self.emit(f"while (__bool({self.expr(s.test)})) {{")
            self.depth += 1; self.block(s.body); self.depth -= 1
            self.emit("}")
        elif isinstance(s, ast.For):
            if s.orelse:
                self.refuse(s, "for ... else")
            if not isinstance(s.target, ast.Name):
                self.refuse(s, "unpacking in a for loop")
            it = s.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range" and "range" not in self.funcs:
                src = f"__range({', '.join(self.expr(a) for a in it.args)})"
            else:
                src = f"[...__iter({self.expr(it)})]"   # snapshot, as Python iterates a live list by index
            self.emit(f"for ({self.name(s.target.id, s.target)} of {src}) {{")
            self.depth += 1; self.block(s.body); self.depth -= 1
            self.emit("}")
        elif isinstance(s, ast.FunctionDef):
            a = s.args
            if (s.decorator_list or a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.posonlyargs
                    or a.kw_defaults):
                self.refuse(s, "decorators, default, keyword or star parameters")
            params = [self.name(x.arg, x) for x in a.args]
            self.emit(f"function {self.name(s.name, s)}({', '.join(params)}) {{")
            self.depth += 1
            local = [n for n in self.assigned_names(s.body) if n not in params]
            if local:
                self.emit("let " + ", ".join(self.name(n, s) for n in local) + ";")
            self.block(s.body)
            self.emit("return null;")
            self.depth -= 1
            self.emit("}")
        elif isinstance(s, ast.Return):
            self.emit(f"return {self.expr(s.value) if s.value else 'null'};")
        elif isinstance(s, ast.Break):
            self.emit("break;")
        elif isinstance(s, ast.Continue):
            self.emit("continue;")
        elif isinstance(s, ast.Pass):
            self.emit(";")
        else:
            self.refuse(s, f"{type(s).__name__} statements")


def python_to_javascript(source: str) -> str:
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        raise Refusal("PARSE_FAILED", f"python line {e.lineno}: {e.msg}")
    t = _T()
    t.funcs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            t.refuse(n, "global / nonlocal")
        if isinstance(n, ast.FunctionDef) and n not in tree.body:
            t.refuse(n, "nested functions")
    t.emit("// Translated by the EmoNexus Engine (python -> javascript). A product of MathSphere Nexus.")
    t.emit(f"// source sha256 {sha256_text(source)}")
    t.emit("__run(() => {")
    t.depth += 1
    names = [n for n in t.assigned_names(tree.body) if n not in t.funcs]
    if names:
        t.emit("let " + ", ".join(t.name(n, tree) for n in names) + ";")
    for s in tree.body:
        if isinstance(s, ast.FunctionDef):
            t.stmt(s)
    for s in tree.body:
        if not isinstance(s, ast.FunctionDef):
            t.stmt(s)
    t.depth -= 1
    t.emit("});")
    return "\n".join(t.out) + "\n"


def _run(cmd, path, timeout):
    try:
        p = subprocess.run(cmd + [path], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Refusal("BEHAVIOUR_MISMATCH", f"{cmd[0]} did not finish within {timeout}s; nothing is proven")
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def translate_program(source: str, src="python", dst="javascript", timeout=20):
    """Translate and prove. Returns (javascript, proof)."""
    if (src, dst) != ("python", "javascript"):
        raise Refusal("ENGINE_ROUTE_NOT_BUILT",
                      f"program route {src} -> {dst}; built: python -> javascript")
    js_body = python_to_javascript(source)
    node = shutil.which("node")
    if not node:
        raise Refusal("RUNTIME_UNAVAILABLE", "Node.js is needed to prove the translation's behaviour")
    full_js = runtime_js() + "\n" + js_body
    with tempfile.TemporaryDirectory() as d:
        py, js = os.path.join(d, "source.py"), os.path.join(d, "translated.js")
        open(py, "w", encoding="utf-8").write(source)
        open(js, "w", encoding="utf-8").write(full_js)
        pr = _run([sys.executable, "-I"], py, timeout)
        jr = _run([node], js, timeout)
    py_ok, js_ok = pr[0] == 0, jr[0] == 0
    py_kind = js_kind = None
    if not py_ok:
        py_kind = (pr[2].strip().splitlines() or [""])[-1].split(":")[0].strip()
    if not js_ok:
        err = jr[2].strip()
        first = err.splitlines()[0] if err else ""
        if "ReferenceError" in err and " is not defined" in err:
            js_kind = "NameError"                       # Python's NameError, raised by the JS engine
        elif re.match(r"^[A-Z]\w*Error: ", first) and "\n    at " not in err:
            js_kind = first.split(":")[0]               # a Python error raised by the runtime
        else:
            js_kind = "internal JavaScript error: " + (err.splitlines() or ["?"])[-1][:160]
    if not py_ok and not js_ok and py_kind != js_kind:
        raise Refusal("BEHAVIOUR_MISMATCH", f"both failed, but differently (python {py_kind}, node {js_kind})")
    if pr[1] != jr[1] or py_ok != js_ok:
        detail = "stdout differs" if pr[1] != jr[1] else f"exit status differs (python {pr[0]}, node {jr[0]})"
        if jr[2] and not js_ok and "PyError" not in jr[2]:
            detail += f"; node said: {jr[2].strip().splitlines()[-1][:200]}"
        raise Refusal("BEHAVIOUR_MISMATCH", detail)
    proof = {
        "route": "python -> javascript",
        "source_sha256": sha256_text(source),
        "output_sha256": sha256_text(full_js),
        "behaviour": ("proven for this run: Python and Node printed the same "
                      f"{len(pr[1].splitlines())} lines and both " + ("succeeded" if py_ok else f"stopped with {py_kind}")),
        "stdout_sha256": sha256_text(pr[1]),
        "python": sys.version.split()[0],
        "node": subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip(),
        "scope": "behaviour is proven for the run that was made; the program takes no input",
    }
    return full_js, proof
