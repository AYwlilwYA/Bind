"""Bind VR static gate for the unified definition/activation graph.

The graph is a value, not executable Python. Object order is never semantic;
arrays explicitly carry activation/evaluation order. Stable input port IDs must
be bound exactly once. Local types/effects are derived, not repeated in IR.
`any` records a genuinely dynamic boundary, not a static type-safety proof.
"""
from copy import deepcopy
import math


class CheckError(ValueError):
    def __init__(self, code, message, path="$"):
        self.code, self.message, self.path = code, message, path
        super().__init__(f"{code}: {message} [{path}]")


def require(ok, message, path="$", code="E_SCHEMA"):
    if not ok:
        raise CheckError(code, message, path)


def ident(x):
    return type(x) is str and bool(x)


def fields(x, required, optional=(), path="$"):
    require(type(x) is dict, "expected object", path)
    require(set(required) <= x.keys() <= set(required) | set(optional),
            f"wrong fields; missing={sorted(set(required)-x.keys())}, extra={sorted(x.keys()-set(required)-set(optional))}", path)


MAX_DEPTH = 160
MAX_NODES = 2_000_000
MAX_BYTES = 64 * 1024 * 1024


def transport(value):
    """Bound logical JSON tree size before copying, hashing or walking aliases."""
    active, memo = set(), {}

    def bounded(n, b, depth, path):
        require(n <= MAX_NODES and b <= MAX_BYTES and depth <= MAX_DEPTH,
                "logical graph resource limit exceeded", path, "E_RESOURCE")
        return n, b, depth

    def text_size(text, path):
        require(len(text) <= MAX_BYTES, "graph text too large", path, "E_RESOURCE")
        try:
            size = sum(len(text[i:i+4096].encode("utf-8")) for i in range(0, len(text), 4096))
        except UnicodeEncodeError as exc:
            raise CheckError("E_SCHEMA", "invalid Unicode", path) from exc
        return size + 8

    def visit(x, path, level):
        require(level <= MAX_DEPTH, "graph nesting exceeds limit", path, "E_RESOURCE")
        kind = type(x)
        if kind is str:
            return bounded(1, text_size(x, path), 0, path)
        if kind in (dict, list):
            key = id(x)
            require(key not in active, "cyclic JSON graph", path)
            if key in memo:
                n, b, depth = memo[key]
                require(level + depth <= MAX_DEPTH, "graph nesting exceeds limit", path, "E_RESOURCE")
                return n, b, depth
            minimum = 1 + len(x) * (2 if kind is dict else 1)
            bounded(minimum, minimum * 8, 0, path)
            active.add(key)
            n, b, depth = 1, 8, 0
            if kind is dict:
                require(all(type(k) is str for k in x), "object keys must be text", path)
                members = ((k, x[k]) for k in sorted(x))
            else:
                members = enumerate(x)
            for k, item in members:
                if kind is dict:
                    n += 1
                    b += text_size(k, path)
                child_path = (path + "/" + (str(k) if not isinstance(k, str) else k[:100]))[-1024:]
                cn, cb, cd = visit(item, child_path, level + 1)
                n, b, depth = bounded(n+cn, b+cb, max(depth, cd+1), path)
            active.remove(key)
            memo[key] = n, b, depth
            return memo[key]
        if kind is float:
            require(math.isfinite(x), "nonfinite number", path)
        else:
            require(x is None or kind in (int, bool), "non-JSON graph value", path)
        return bounded(1, max(8, (x.bit_length()+7)//8) if kind is int else 8, 0, path)

    visit(value, "$", 0)


TYPES = frozenset(("any", "i64", "bool", "text", "unit", "group", "task", "context"))
I64_MIN, I64_MAX = -(1 << 63), (1 << 63)-1


def type_valid(t, variables=()):
    if type(t) is str:
        return t in TYPES or t in variables
    if type(t) is not dict or len(t) != 1:
        return False
    if "list" in t or "cell" in t:
        return type_valid(next(iter(t.values())), variables)
    if "record" in t:
        value = t["record"]
        return type(value) is dict and all(ident(k) and type_valid(v, variables) for k, v in value.items())
    if "closure" in t:
        value = t["closure"]
        if (type(value) is not dict or not {"params", "returns"} <= value.keys() <= {"params", "returns", "target", "type_params"}
                or type(value["params"]) is not dict):
            return False
        params = value.get("type_params", [])
        if not (type(params) is list and all(ident(p) and p not in TYPES for p in params) and len(set(params)) == len(params)):
            return False
        scope = tuple(variables) + tuple(params)
        return (("target" not in value or ident(value["target"])) and
                all(ident(k) and type_valid(v, scope) for k,v in value["params"].items()) and
                type_valid(value["returns"], scope))
    return False


def compatible(actual, expected):
    if actual == expected or actual == "any" or expected == "any":
        return True
    if type(actual) is not dict or type(expected) is not dict or actual.keys() != expected.keys():
        return False
    if "list" in actual:
        return compatible(actual["list"], expected["list"])
    if "cell" in actual:
        # Mutable cell type is invariant; an opaque dynamic boundary is still
        # checked by runtime, but known different contents cannot be swapped.
        return actual["cell"] == expected["cell"] or actual["cell"] == "any" or expected["cell"] == "any"
    if "record" in actual:
        return actual["record"].keys() == expected["record"].keys() and all(
            compatible(actual["record"][k], expected["record"][k]) for k in expected["record"])
    if "closure" in actual:
        a, e = actual["closure"], expected["closure"]
        return a["params"] == e["params"] and compatible(a["returns"], e["returns"])
    return False


def merge_type(a, b):
    if a == b:
        return a
    if type(a) is dict and type(b) is dict and a.keys() == b.keys():
        if "list" in a:
            return {"list": merge_type(a["list"], b["list"])}
        if "record" in a and a["record"].keys() == b["record"].keys():
            return {"record": {k: merge_type(a["record"][k], b["record"][k]) for k in sorted(a["record"])}}
    return "any"


def literal_type(value, path):
    if value is None:
        return "unit"
    if type(value) is bool:
        return "bool"
    if type(value) is int:
        require(I64_MIN <= value <= I64_MAX, "integer outside i64 range", path, "E_TYPE")
        return "i64"
    if type(value) is str:
        return "text"
    if type(value) is list:
        result = None
        for item in value:
            t = literal_type(item, path)
            result = t if result is None else merge_type(result, t)
        return {"list": "any" if result is None else result}
    if type(value) is dict:
        require(all(ident(k) for k in value), "empty record field ID", path)
        return {"record": {k: literal_type(value[k], path) for k in sorted(value)}}
    raise CheckError("E_TYPE", "unsupported literal type", path)


def _sig(params, returns, effect="pure"):
    return {"arity": len(params), "params": params, "returns": returns, "effect": effect}


# One explicit primitive signature catalog, shared with the interpreter/host.
# Specialized inference for collection/cell operations appears below.
BUILTIN_PRIMITIVES = {
    **{x: _sig(["i64", "i64"], "i64") for x in ("add", "sub", "mul", "div", "mod", "int_add")},
    **{x: _sig(["i64", "i64"], "bool") for x in ("lt", "le", "gt", "ge", "less")},
    **{x: _sig(["any", "any"], "bool") for x in ("eq", "ne")},
    **{x: _sig(["bool", "bool"], "bool") for x in ("and", "or")},
    "not": _sig(["bool"], "bool"), "select": _sig(["bool", "any", "any"], "any"),
    "len": _sig(["any"], "i64"), "get": _sig(["any", "any"], "any"),
    "append": _sig([{"list": "any"}, "any"], {"list": "any"}),
    "remove": _sig([{"list": "any"}, "i64"], {"list": "any"}),
    "concat": _sig(["text", "text"], "text"), "is_list": _sig(["any"], "bool"), "is_record": _sig(["any"], "bool"),
    "alloc": _sig(["any"], {"cell": "any"}, "heap_alloc"),
    "read": _sig([{"cell": "any"}], "any", "heap_read"),
    "write": _sig([{"cell": "any"}, "any"], "bool", "heap_write"),
    "cell_read": _sig(["text"], "any", "read"),
    "cell_write": _sig(["text", "any"], "bool", "write"),
    "group_new": _sig(["i64", "i64"], "group", "activation"),
    "group_close": _sig(["group"], "bool", "activation"),
    "group_cancel": _sig(["group", "task"], "bool", "activation"),
    "context_id": _sig([], "context"), "now": _sig([], "i64", "time"),
}
EFFECTS = frozenset(("pure", "read", "write", "heap_alloc", "heap_read", "heap_write", "activation", "time", "external"))


def primitive_specs(extra=None):
    result = deepcopy(BUILTIN_PRIMITIVES)
    if extra is None:
        return result
    transport(extra)
    require(type(extra) is dict, "primitive registry must be object", "$primitives")
    for name, desc in extra.items():
        p = "$primitives/" + name
        require(ident(name) and name not in result, "cannot override core primitive", p)
        fields(desc, ("arity", "returns", "effect"), ("params",), p)
        arity = desc["arity"]
        require(type(arity) is int and 0 <= arity <= 1024, "invalid primitive arity", p)
        params = desc.get("params", ["any"] * arity)
        require(type(params) is list and len(params) == arity and all(type_valid(t) for t in params), "invalid primitive parameters", p)
        require(type_valid(desc["returns"]) and type(desc["effect"]) is str and desc["effect"] in EFFECTS, "invalid primitive return/effect", p)
        result[name] = {**desc, "params": params}
    return result


MAX_TYPE_NODES = 16_384
MAX_TYPE_BYTES = 1_048_576


def _project_type(typ, substitutions, *, path="$type"):
    """Bound one-step generic materialization before allocating expansions."""
    memo = {}

    def bounded(size):
        nodes, bytes_, depth = size
        require(nodes <= MAX_TYPE_NODES and bytes_ <= MAX_TYPE_BYTES and depth <= MAX_DEPTH,
                "generic type expansion resource limit exceeded", path, "E_RESOURCE")
        return size

    def string(value):
        return bounded((1, 8+len(value.encode("utf-8")), 0))

    def combine(items, *, mapping=False):
        nodes, bytes_, depth = 1, 8, 0
        for key, size in items:
            if mapping:
                kn, kb, _ = string(key); nodes += kn; bytes_ += kb
            sn, sb, sd = size
            nodes, bytes_, depth = bounded((nodes+sn, bytes_+sb, max(depth,sd+1)))
        return nodes, bytes_, depth

    def visit(value, projected):
        if type(value) is str:
            if projected and value in substitutions:
                return visit(substitutions[value], False)
            return string(value)
        key = (id(value), projected)
        if key in memo:
            return memo[key]
        if type(value) is dict:
            if projected and "record" in value:
                result = combine((("record", combine(((k, visit(t, True)) for k,t in value["record"].items()),mapping=True)),),mapping=True)
            elif projected and ("list" in value or "cell" in value):
                kind = next(iter(value))
                result = combine(((kind,visit(value[kind],True)),),mapping=True)
            else:
                result = combine(((k,visit(t,False)) for k,t in value.items()),mapping=True)
        elif type(value) is list:
            result = combine(((None,visit(t,False)) for t in value))
        else:
            result = (1,8,0)
        memo[key] = result
        return result

    return visit(typ, True)


def _substitute(typ, substitutions):
    if type(typ) is str:
        return substitutions.get(typ, typ)
    if "list" in typ:
        return {"list": _substitute(typ["list"], substitutions)}
    if "cell" in typ:
        return {"cell": _substitute(typ["cell"], substitutions)}
    if "record" in typ:
        return {"record": {key: _substitute(value, substitutions) for key, value in typ["record"].items()}}
    return typ


def substitute(typ, substitutions):
    _project_type(typ, substitutions)
    return _substitute(typ, substitutions)


def unify(formal, actual, variables, mapped, path):
    if type(formal) is str and formal in variables:
        if formal in mapped:
            prior = mapped[formal]
            require(compatible(prior, actual), f"generic parameter {formal} inferred inconsistently", path, "E_TYPE")
            if prior == "any":
                mapped[formal] = actual
        else:
            mapped[formal] = actual
        return
    if type(formal) is dict and type(actual) is dict and formal.keys() == actual.keys():
        if "list" in formal or "cell" in formal:
            key = next(iter(formal))
            unify(formal[key], actual[key], variables, mapped, path)
            return
        if "record" in formal and formal["record"].keys() == actual["record"].keys():
            for field in sorted(formal["record"]):
                unify(formal["record"][field], actual["record"][field], variables, mapped, path)
            return
    require(compatible(actual, substitute(formal, mapped)), f"expected {formal!r}, got {actual!r}", path, "E_TYPE")


class _Env:
    def __init__(self, params, local=None):
        # Function parameters are initial local bindings, not immutable
        # inherited defaults. A null bind detaches that local slot, including an
        # initial parameter. VersionStore overlays have a separate inherited
        # definition lookup rule.
        self.params = params
        self.local = dict(params) if local is None else dict(local)

    def copy(self):
        return _Env(self.params, self.local)

    def get(self, key, path):
        require(ident(key) and key in self.local, "unbound reference", path, "E_REF")
        return self.local[key]

    def bind(self, key, typ, path):
        require(ident(key), "invalid binding identity", path)
        # Rebinding an existing data slot may be observed by a captured closure.
        # Do not silently change the known type of that live cell. An explicit
        # local unbind/new slot is different and starts a fresh inferred type.
        if key in self.local:
            prior = self.local[key]
            require(compatible(typ, prior), f"binding changed inferred type: {prior!r} -> {typ!r}", path, "E_TYPE")
            self.local[key] = prior if typ == "any" else typ
        else:
            self.local[key] = typ

    def remove(self, key, path):
        require(ident(key), "invalid binding identity", path)
        # Erasing an absent local binding is a no-op. Captured cells remain
        # alive via independent roots, but this local name no longer resolves.
        self.local.pop(key, None)

    def join(self, other):
        result = {}
        for key in self.local.keys() | other.local.keys():
            a = self.local.get(key)
            b = other.local.get(key)
            if a is not None and b is not None:
                result[key] = merge_type(a, b)
        return _Env(self.params, result)


class _Checker:
    def __init__(self, graph, extra):
        self.graph = graph
        self.specs = primitive_specs(extra)
        self.defs = graph.get("defs") if type(graph) is dict else None
        self.info = {}

    def header(self):
        fields(self.graph, ("schema", "entry", "defs"))
        require(type(self.graph["schema"]) is int and self.graph["schema"] == 1, "unknown graph schema")
        require(type(self.defs) is dict and self.defs, "defs must be a nonempty map")
        require(ident(self.graph["entry"]) and self.graph["entry"] in self.defs, "unknown entry", "$/entry", "E_REF")
        for fid in sorted(self.defs):
            p = "$/defs/"+fid
            fn = self.defs[fid]
            require(ident(fid), "empty definition ID", p)
            fields(fn, ("params", "returns", "body"), ("exits", "type_params"), p)
            types = fn.get("type_params", [])
            require(type(types) is list and all(ident(t) and t not in TYPES for t in types) and len(set(types)) == len(types), "invalid type parameters", p)
            params = fn["params"]
            require(type(params) is dict and all(ident(k) and type_valid(t, types) for k,t in params.items()), "invalid stable parameter ports/types", p)
            require(type_valid(fn["returns"], types), "invalid return type", p, "E_TYPE")
            exits = fn.get("exits", ["value"])
            require(type(exits) is list and exits and all(ident(x) for x in exits) and len(set(exits)) == len(exits), "invalid end reasons", p)
            require(type(fn["body"]) is list, "body must be an ordered activation list", p)
            self.info[fid] = {"effects": set(), "reads": set(), "writes": set(), "calls": [], "spawns": [], "atomic_calls": [], "requires_atomic": False, "atomic_regions": False}

    def effect(self, effect, path, atomic, key=None):
        self.current["effects"].add(effect)
        if effect == "read":
            self.current["reads"].add(key if key is not None else "*")
        if effect == "write":
            self.current["writes"].add(key if key is not None else "*")
            if not atomic:
                self.current["requires_atomic"] = True
        if atomic:
            require(effect in ("pure", "read", "write"), "effect not permitted in atomic retry region: "+effect, path, "E_ATOMIC")

    def same(self, actual, expected, path):
        require(compatible(actual, expected), f"expected {expected!r}, got {actual!r}", path, "E_TYPE")

    def call_target(self, target, path):
        require(ident(target) and target in self.defs, "unknown definition reference", path, "E_REF")
        return self.defs[target]

    def edges(self, args, params, env, path, atomic, *, partial=False, variables=()):
        require(type(args) is list, "inputs must be ordered port/value edges", path)
        seen, inferred = set(), {}
        for i, edge in enumerate(args):
            q = f"{path}/{i}"
            fields(edge, ("port", "value"), path=q)
            port = edge["port"]
            require(ident(port) and port in params, "unknown input port", q, "E_PORT")
            require(port not in seen, "input port bound twice", q, "E_PORT")
            seen.add(port)
            actual = self.expr(edge["value"], env, q+"/value", atomic)
            unify(params[port], actual, variables, inferred, q)
        if not partial:
            require(seen == params.keys(), "missing required input ports: "+repr(sorted(params.keys()-seen)), path, "E_PORT")
        return seen, inferred

    def call_result(self, fn, inferred, path):
        unresolved = set(fn.get("type_params", [])) - inferred.keys()
        require(not unresolved, "cannot infer generic parameters: "+repr(sorted(unresolved)), path, "E_TYPE")
        result = substitute(fn["returns"], inferred)
        if fn.get("exits", ["value"]) != ["value"]:
            return {"record": {"reason": "text", "value": result}}
        return result

    def note_call(self, target, atomic, path):
        self.current["calls"].append((target, bool(atomic), path))
        if atomic:
            self.current["atomic_calls"].append((target, path))

    def prim(self, expr, env, path, atomic):
        fields(expr, ("op", "name", "args"), path=path)
        name = expr["name"]
        require(ident(name) and name in self.specs, "unknown primitive", path, "E_REF")
        spec = self.specs[name]
        args = expr["args"]
        require(type(args) is list and len(args) == spec["arity"], "primitive arity mismatch", path, "E_PORT")
        types = [self.expr(arg, env, f"{path}/args/{i}", atomic) for i,arg in enumerate(args)]
        for actual, expected in zip(types, spec["params"]):
            self.same(actual, expected, path)
        key = args[0].get("value") if name in ("cell_read", "cell_write") and type(args[0]) is dict and args[0].get("op") == "const" and type(args[0].get("value")) is str else None
        self.effect(spec["effect"], path, atomic, key)
        if name in ("eq", "ne"):
            self.same(types[0], types[1], path)
        if name == "select":
            return merge_type(types[1], types[2])
        if name == "len":
            require(types[0] in ("any", "text") or type(types[0]) is dict and ("list" in types[0] or "record" in types[0]), "len requires a sequence or record", path, "E_TYPE")
        if name == "get":
            collection, index = types
            if type(collection) is dict and "list" in collection:
                self.same(index, "i64", path)
                return collection["list"]
            if type(collection) is dict and "record" in collection:
                self.same(index, "text", path)
                key_expr = args[1]
                if key_expr.get("op") == "const":
                    key = key_expr["value"]
                    require(type(key) is str and key in collection["record"], "unknown record field", path, "E_REF")
                    return collection["record"][key]
                return "any"
            require(collection == "any", "get requires a list or record", path, "E_TYPE")
            return "any"
        if name == "append" and type(types[0]) is dict:
            self.same(types[1], types[0]["list"], path)
            return {"list": merge_type(types[0]["list"], types[1])}
        if name == "remove":
            return types[0]
        if name == "alloc":
            return {"cell": types[0]}
        if name == "read" and type(types[0]) is dict:
            return types[0]["cell"]
        if name == "write" and type(types[0]) is dict:
            self.same(types[1], types[0]["cell"], path)
        return spec["returns"]

    def expr(self, expr, env, path, atomic):
        require(type(expr) is dict and ident(expr.get("op")), "expected expression", path)
        op = expr["op"]
        if op == "const":
            fields(expr, ("op", "value"), path=path)
            return literal_type(expr["value"], path)
        if op == "ref":
            fields(expr, ("op", "id"), path=path)
            return env.get(expr["id"], path)
        if op == "record":
            fields(expr, ("op", "fields"), path=path)
            require(type(expr["fields"]) is dict and all(ident(k) for k in expr["fields"]), "invalid record fields", path)
            return {"record": {k: self.expr(expr["fields"][k], env, path+"/fields/"+k, atomic) for k in sorted(expr["fields"])}}
        if op == "list":
            fields(expr, ("op", "items"), path=path)
            require(type(expr["items"]) is list, "list items must be ordered list", path)
            result = None
            for i, item in enumerate(expr["items"]):
                t = self.expr(item, env, f"{path}/items/{i}", atomic)
                result = t if result is None else merge_type(result, t)
            return {"list": "any" if result is None else result}
        if op == "prim":
            return self.prim(expr, env, path, atomic)
        if op in ("call", "closure"):
            name = "args" if op == "call" else "captures"
            fields(expr, ("op", "target", name), path=path)
            target = expr["target"]
            fn = self.call_target(target, path)
            variables = fn.get("type_params", [])
            seen, inferred = self.edges(expr[name], fn["params"], env, path+"/"+name, atomic, partial=op=="closure", variables=variables)
            if op == "closure":
                self.effect("heap_alloc", path, atomic)
                remaining = {k: substitute(t, inferred) for k,t in fn["params"].items() if k not in seen}
                returns = substitute(fn["returns"], inferred)
                if fn.get("exits", ["value"]) != ["value"]:
                    returns = {"record": {"reason": "text", "value": returns}}
                return {"closure": {"target": target, "params": remaining, "returns": returns,
                                     "type_params": [t for t in variables if t not in inferred]}}
            self.note_call(target, atomic, path)
            return self.call_result(fn, inferred, path)
        if op == "invoke":
            fields(expr, ("op", "value", "args"), path=path)
            # Closures hold mutable heap binding cells. A shared CellStore
            # transaction cannot roll back a captured-cell write on retry, so
            # closure invocation is conservatively outside this boundary.
            require(not atomic, "closure invocation is not transaction-replay-safe", path, "E_ATOMIC")
            t = self.expr(expr["value"], env, path+"/value", atomic)
            if t == "any":
                require(type(expr["args"]) is list, "inputs must be ordered port/value edges", path)
                seen = set()
                for i, edge in enumerate(expr["args"]):
                    fields(edge, ("port", "value"), path=path)
                    require(ident(edge["port"]) and edge["port"] not in seen, "duplicate/invalid input port", path, "E_PORT")
                    seen.add(edge["port"])
                    self.expr(edge["value"], env, f"{path}/args/{i}", atomic)
                self.current["effects"].add("dynamic_call")
                require(not atomic, "dynamic call cannot be proved transaction-safe", path, "E_ATOMIC")
                return "any"
            require(type(t) is dict and "closure" in t, "invoke requires callable value", path, "E_TYPE")
            signature = t["closure"]
            variables = signature.get("type_params", [])
            _, inferred = self.edges(expr["args"], signature["params"], env, path+"/args", atomic, variables=variables)
            require(set(variables) <= inferred.keys(), "cannot infer closure type parameters", path, "E_TYPE")
            if "target" in signature:
                self.call_target(signature["target"], path)
                self.note_call(signature["target"], atomic, path)
            else:
                self.current["effects"].add("dynamic_call")
                require(not atomic, "dynamic call cannot be proved transaction-safe", path, "E_ATOMIC")
            return substitute(signature["returns"], inferred)
        raise CheckError("E_OP", "unknown expression operation", path)

    def block(self, block, env, path, atomic):
        require(type(block) is list, "activation region must be ordered array", path)
        env = env.copy()
        ended = False
        for index, stmt in enumerate(block):
            p = f"{path}/{index}"
            require(type(stmt) is dict and ident(stmt.get("op")), "expected activation", p)
            op = stmt["op"]
            if op == "bind":
                fields(stmt, ("op", "target", "value"), path=p)
                if stmt["value"] is None:
                    env.remove(stmt["target"], p)
                else:
                    env.bind(stmt["target"], self.expr(stmt["value"], env, p+"/value", atomic), p)
            elif op == "activate":
                fields(stmt, ("op", "mode", "cond", "body"), ("else",), p)
                require(stmt["mode"] in ("once", "keep"), "unknown activation mode", p)
                self.same(self.expr(stmt["cond"], env, p+"/cond", atomic), "bool", p)
                yes, yend = self.block(stmt["body"], env, p+"/body", atomic)
                if stmt["mode"] == "once":
                    no, nend = self.block(stmt.get("else", []), env, p+"/else", atomic)
                    env = no if yend and not nend else yes if nend and not yend else yes.join(no)
                    ended = ended or (yend and nend)
                else:
                    # May execute zero times. Check the next-iteration join,
                    # so an unbind in a loop cannot invalidate later reads.
                    looping = env if yend else env.join(yes)
                    if not yend:
                        self.same(self.expr(stmt["cond"], looping, p+"/cond(reentry)", atomic), "bool", p)
                        self.block(stmt["body"], looping, p+"/body(reentry)", atomic)
                    env, nend = self.block(stmt.get("else", []), looping, p+"/else", atomic)
                    ended = ended or nend
            elif op == "end":
                fields(stmt, ("op", "value"), ("reason", "target"), p)
                require(stmt.get("target", "current") == "current", "end may only target current activation instance", p, "E_END")
                require(stmt.get("reason", "value") in self.fn.get("exits", ["value"]), "undeclared end reason", p, "E_END")
                require(not atomic, "cannot end frame directly in atomic region", p, "E_ATOMIC")
                self.same(self.expr(stmt["value"], env, p+"/value", atomic), self.fn["returns"], p)
                ended = True
            elif op == "atomic":
                fields(stmt, ("op", "body"), path=p)
                require(not atomic, "nested atomic region unsupported", p, "E_ATOMIC")
                self.current["atomic_regions"] = True
                env, inner_end = self.block(stmt["body"], env, p+"/body", True)
                require(not inner_end, "atomic region may not end frame", p, "E_ATOMIC")
            elif op == "emit":
                fields(stmt, ("op", "event", "value"), ("target",), p)
                require(ident(stmt["event"]), "invalid event port", p)
                self.effect("activation", p, atomic)
                self.expr(stmt["value"], env, p+"/value", atomic)
                if "target" in stmt:
                    self.same(self.expr(stmt["target"], env, p+"/target", atomic), "context", p)
            elif op == "wait":
                fields(stmt, ("op", "event", "target"), ("timeout",), p)
                require(ident(stmt["event"]), "invalid event port", p)
                self.effect("activation", p, atomic)
                if "timeout" in stmt:
                    self.same(self.expr(stmt["timeout"], env, p+"/timeout", atomic), "i64", p)
                env.bind(stmt["target"], {"record": {"status": "text", "value": "any"}}, p)
            elif op == "spawn":
                fields(stmt, ("op", "group", "target", "args"), ("bind",), p)
                self.effect("activation", p, atomic)
                self.same(self.expr(stmt["group"], env, p+"/group", atomic), "group", p)
                target = stmt["target"]
                fn = self.call_target(target, p)
                _, inferred = self.edges(stmt["args"], fn["params"], env, p+"/args", atomic, variables=fn.get("type_params", []))
                self.call_result(fn, inferred, p)
                self.current["spawns"].append((target,p))
                if "bind" in stmt:
                    env.bind(stmt["bind"], "task", p)
            elif op == "join":
                fields(stmt, ("op", "group", "target"), path=p)
                self.effect("activation", p, atomic)
                self.same(self.expr(stmt["group"], env, p+"/group", atomic), "group", p)
                env.bind(stmt["target"], {"list": "any"}, p)
            else:
                raise CheckError("E_OP", "unknown activation operation", p)
        return env, ended

    def analyze(self):
        self.header()
        for fid in sorted(self.defs):
            self.current = self.info[fid]
            self.fn = self.defs[fid]
            _, end = self.block(self.fn["body"], _Env(self.fn["params"]), "$/defs/"+fid+"/body", False)
            require(end, "activation may finish without an end reason", "$/defs/"+fid, "E_END")
        # Propagate effects and transaction requirements transitively until
        # stable. Recursion is not graph expansion; each finite definition's
        # finite sets converge. A spawn's effects are in a separate context.
        changed = True
        while changed:
            changed = False
            for fid, info in self.info.items():
                for target, inside, path in info["calls"]:
                    callee = self.info[target]
                    for key in ("effects", "reads", "writes"):
                        before = len(info[key])
                        info[key].update(callee[key])
                        changed |= len(info[key]) != before
                    if callee["atomic_regions"] and not info["atomic_regions"]:
                        info["atomic_regions"] = True
                        changed = True
                    if not inside and callee["requires_atomic"] and not info["requires_atomic"]:
                        info["requires_atomic"] = True
                        changed = True
        for fid, info in self.info.items():
            for target, path in info["spawns"]:
                require(not self.info[target]["requires_atomic"], "spawn target requires an enclosing atomic activation", path, "E_ATOMIC")
            for target, path in info["atomic_calls"]:
                callee = self.info[target]
                forbidden = callee["effects"] - {"pure", "read", "write"}
                require(not forbidden, "called definition has forbidden transaction effects: "+repr(sorted(forbidden)), path, "E_ATOMIC")
                require(not callee["atomic_regions"], "called definition would create nested atomic region", path, "E_ATOMIC")
        require(not self.info[self.graph["entry"]]["requires_atomic"], "root has shared write without atomic activation", "$/entry", "E_ATOMIC")
        return {"definitions": {fid: {"effects": sorted(info["effects"] - {"pure"}), "reads": sorted(info["reads"]),
                                      "writes": sorted(info["writes"]), "requires_atomic": info["requires_atomic"],
                                      "calls": sorted({target for target, _, _ in info["calls"]}),
                                      "spawns": sorted({target for target, _ in info["spawns"]})}
                                for fid, info in sorted(self.info.items())}}


def analyze(graph, primitives=None):
    transport(graph)
    try:
        return _Checker(graph, primitives).analyze()
    except RecursionError as exc:
        raise CheckError("E_RESOURCE", "graph checking recursion limit") from exc


def check(graph, primitives=None):
    analyze(graph, primitives)
    return None
