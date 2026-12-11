from pathlib import Path
from lark import Lark
from lark.visitors import Interpreter
import sys, re
from typing import Any, Callable, TypeAlias

RuntimeValue: TypeAlias = Any
import runtime

GRAMMAR = Path(__file__).parent / "grammer.lark"

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass

def format_val(v):
    if v is True: return "true"
    elif v is False: return "false"
    elif v is None: return "null"
    return repr(v)

class ArrayObject:
    def __init__(self, elements: list[RuntimeValue] | None) -> None: self.elements: list[RuntimeValue] = elements if elements is not None else []
    def __getitem__(self, index: int) -> RuntimeValue:
        if type(index) is not int:
            raise TypeError("Array index must be an integer")
        if index < -len(self.elements) or index >= len(self.elements):
            return None
        return self.elements[index]

    def __repr__(self):
        items = []
        for e in self.elements:
            if isinstance(e, (ArrayObject, DictObject)): items.append(repr(e))
            elif e is True: items.append("true")
            elif e is False: items.append("false")
            elif e is None: items.append("null")
            else: items.append(repr(e))
        return f"[{', '.join(items)}]"

class DictObject:
    def __init__(self, elements: dict[str, RuntimeValue]) -> None: self.elements: dict[str, RuntimeValue] = dict(elements)

    def get(self, key):
        if key not in self.elements: raise KeyError(f"Key '{key}' not registered!")
        return self.elements[key]

    def set(self, key, value):
        self.elements[key] = value
        return value

    def __repr__(self):
        items = []
        for k, v in self.elements.items():
            if isinstance(v, (ArrayObject, DictObject)): val_str = repr(v)
            elif v is True: val_str = "true"
            elif v is False: val_str = "false"
            elif v is None: val_str = "null"
            else: val_str = repr(v)
            items.append(f"{repr(k)}: {val_str}")
        return f"{{{', '.join(items)}}}"

class FunctionObject:
    def __init__(self, name: str, param: list[str], block: Any, closure: 'Environment', defaults: dict[str, Any] | None = None, is_rest: bool = False) -> None:
        self.name = name
        self.param = param
        self.block = block
        self.closure = closure
        self.defaults = defaults
        self.is_rest = is_rest

    def __repr__(self): return f"<function {self.name}({', '.join(self.param)})>"

class PythonObject:
    def __init__(self, name: str, func: Callable[..., RuntimeValue]) -> None:
        self.name = name
        self.func = func
    def __repr__(self): return f"<python-function {self.name}>"

class RangeObject:
    def __init__(self, start: int, end: int) -> None:
        self.start = start
        self.end = end
        if start <= end: self.elements = list(range(start, end + 1))
        else: self.elements = list(range(start, end - 1, -1))

    def __repr__(self): return f"[{', '.join(map(str, self.elements))}]"

class StructObject:
    def __init__(self, name: str, body: list[Any], instance: 'Environment') -> None:
        self.name = name
        self.body = body
        self.instance = instance

    def __repr__(self): return f"<struct {self.name}>"

class StructInstance:
    def __init__(self, struct_def: StructObject) -> None:
        self.struct_def = struct_def
        self.fields = {}

        local_env = Environment(struct_def.instance.source_dir, [], project_root=struct_def.instance.root)
        local_env.env = dict(struct_def.instance.env)
        local_env.const = set(struct_def.instance.const)
        local_env.typedefs = dict(struct_def.instance.typedefs)

        for child in struct_def.body: local_env.visit(child)
        self.fields = dict(local_env.env)

    def get_key(self, key):
        if key not in self.fields: raise KeyError(f"Struct instance not have attribute '{key}'")
        return self.fields[key]

    def set_key(self, key, value):
        if key not in self.fields: raise KeyError(f"Struct instance not have attribute '{key}'")
        self.fields[key] = value
        return value

    def __repr__(self): return f"<struct-instance {self.struct_def.name}>"

ESCAPED_LINES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "\\": "\\",
    '"': '\"',
    "'": "\'"
}

def decode_escaped_lines(text: str) -> str:
    out = []
    i = 0

    while i < len(text):
        ch = text[i]
        if ch == "\\":
            if i + 1 >= len(text): raise SystemError("Trailing backslash in string literal")
            nxt = text[i + 1]

            if nxt not in ESCAPED_LINES: raise SystemError(f"Unknown escape sequence: \\{nxt}")

            if nxt in ESCAPED_LINES: out.append(ESCAPED_LINES[nxt])
            else: out.append("\\" + nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)

class Environment(Interpreter):
    def __init__(self, source_dir: str | Path, cli_args: list[str] | None = None, project_root: str | Path | None = None) -> None:
        super().__init__()
        self.env: dict[str, RuntimeValue] = {}
        self.source_dir = Path(source_dir).resolve()
        self.root = Path(project_root if project_root is not None else source_dir).resolve()

        self.const: set[str] = set()
        self._module_cache: dict[Path, Environment] = {}
        self.packages: dict[str, Any] = {}

        terminal = cli_args if cli_args is not None else (sys.argv[2:] if len(sys.argv) > 2 else [])
        self.env["@"] = ArrayObject(terminal)
        self.typedefs: dict[str, RuntimeValue] = {}

        for attr_name in dir(runtime):
            if not attr_name.startswith("__"):
                attr = getattr(runtime, attr_name)
                if callable(attr) and not isinstance(attr, type):
                    self.env[attr_name] = PythonObject(attr_name, attr)
                elif isinstance(attr, type) and getattr(attr, "__module__", None) == runtime.__name__:
                    cls_instance = attr()
                    for method_name in dir(attr):
                        if not method_name.startswith("_"):
                            method = getattr(cls_instance, method_name, None)
                            if callable(method):
                                self.env[method_name] = PythonObject(method_name, method)

        for class_name in dir(runtime):
            cls = getattr(runtime, class_name)
            if isinstance(cls, type):
                for attr_name in dir(cls):
                    if attr_name.startswith("__") and attr_name.endswith("__"):
                        func = getattr(cls, attr_name)
                        if callable(func):
                            clean_name = attr_name[2:-2]
                            self.env[clean_name] = PythonObject(clean_name, func)

    def start(self, tree: Any) -> RuntimeValue:
        result = None
        for child in tree.children:
            result = self.visit(child)
        return result

    def range_expr(self, tree: Any) -> RangeObject:
        operands = [child for child in tree.children if not hasattr(child, "type") or child.type != "DOTDOT"]
        one = self.visit(operands[0])
        end = self.visit(operands[1])

        if type(one) is not int or type(end) is not int:
            raise TypeError("range boundaries must be integers")
        return RangeObject(one, end)

    def unit(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0])
    def args(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0])
    def expr(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0])

    def number(self, tree: Any) -> int | float:
        raw = str(tree.children[0])
        return float(raw) if any(char in raw for char in ".eE") else int(raw)

    def string(self, tree: Any) -> RuntimeValue:
        raw = str(tree.children[0])[1:-1]
        pattern = r'\${([^}]+)}'

        def replace(match):
            expr_str = match.group(1).strip()
            try:
                if expr_str in self.env: val = self.env[expr_str]
                else:
                    sub_tree = parser.parse(expr_str)
                    val = self.visit(sub_tree)

                if val is True: return "true"
                elif val is False: return "false"
                elif val is None: return "null"

                return decode_escaped_lines(str(val)) if isinstance(val, str) else str(val)
            except Exception as e:
                return f"<eval-error: {expr_str}>"

        arg_str = re.sub(pattern, replace, raw)
        return decode_escaped_lines(arg_str)

    def boolean(self, tree: Any) -> RuntimeValue: return str(tree.children[0]) == "true"
    def var(self, tree: Any) -> RuntimeValue: return self.search(str(tree.children[0]))

    def search(self, name: str) -> RuntimeValue:
        if name not in self.env: raise NameError(f"Undefined '{name}' variable!")
        return self.env[name]

    def register(self, tree: Any) -> RuntimeValue:
        name, value = tree.children
        name = str(name)
        if name in self.const:
            raise TypeError(f"Cannot reassign constant '{name}'")
        value = self.visit(value)
        self.env[name] = value
        return value

    def empty_value(self, tree: Any) -> None:
        name = str(tree.children[0])
        if name in self.const:
            raise TypeError(f"Cannot redeclare constant '{name}'")
        self.env[name] = None
        return None

    def update(self, tree: Any) -> RuntimeValue:
        name, value = tree.children
        name = str(name)
        if name in self.const: raise TypeError(f"Variable '{name}' is a constant!")
        if name not in self.env: raise NameError(f"Undefined '{name}' variable!")

        value = self.visit(value)
        self.env[name] = value
        return value

    def _compound(self, tree, operation: Callable[[Any, Any], Any]) -> RuntimeValue:
        name, value = tree.children
        if name in self.const: raise TypeError(f"Variable '{name}' is constanta!")

        name = str(name)
        if name not in self.env: raise NameError(f"Undefined '{name}' variable!")
        value = self.visit(value)
        self.env[name] = operation(self.search(name), value)
        return self.env[str(name)]

    def add_equal(self, tree: Any) -> RuntimeValue: return self._compound(tree, lambda a, b: a + b)
    def min_equal(self, tree: Any) -> RuntimeValue: return self._compound(tree, lambda a, b: a - b)
    def mul_equal(self, tree: Any) -> RuntimeValue: return self._compound(tree, lambda a, b: a * b)
    def div_equal(self, tree: Any) -> RuntimeValue: return self._compound(tree, lambda a, b: a / b)
    def domain_equal(self, tree: Any) -> RuntimeValue: return self._compound(tree, lambda a, b: a ** b)

    def add(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) + self.visit(tree.children[1])
    def sub(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) - self.visit(tree.children[1])
    def mul(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) * self.visit(tree.children[1])
    def div(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) / self.visit(tree.children[1])
    def domain(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) ** self.visit(tree.children[1])
    def mod(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) % self.visit(tree.children[1])

    def d_equal(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) == self.visit(tree.children[1])
    def n_equal(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) != self.visit(tree.children[1])
    def less_than(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) < self.visit(tree.children[1])
    def greater_than(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) > self.visit(tree.children[1])
    def lt_equal(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) <= self.visit(tree.children[1])
    def gt_equal(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0]) >= self.visit(tree.children[1])

    def and_logic(self, tree: Any) -> RuntimeValue: return bool(self.visit(tree.children[0])) and bool(self.visit(tree.children[1]))
    def or_logic(self, tree: Any) -> RuntimeValue: return bool(self.visit(tree.children[0])) or bool(self.visit(tree.children[1]))
    def not_logic(self, tree: Any) -> RuntimeValue: return not self.visit(tree.children[0])
    def negate(self, tree: Any) -> RuntimeValue:
        value = self.visit(tree.children[0])
        if type(value) not in (int, float):
            raise TypeError("Unary '-' expects a number")
        return -value

    def inc(self, tree: Any) -> RuntimeValue:
        name_token = next(child for child in tree.children if getattr(child, "type", None) == "CNAME")
        name = str(name_token)
        if name in self.const: raise TypeError(f"Variable '{name}' is constant!")
        current = self.search(name)
        if type(current) not in (int, float):
            raise TypeError(f"Cannot increment non-numeric variable '{name}'")
        self.env[name] = current + 1
        return self.env[name]

    def dec(self, tree: Any) -> RuntimeValue:
        name_token = next(child for child in tree.children if getattr(child, "type", None) == "CNAME")
        name = str(name_token)
        if name in self.const: raise TypeError(f"Variable '{name}' is constant!")
        current = self.search(name)
        if type(current) not in (int, float):
            raise TypeError(f"Cannot decrement non-numeric variable '{name}'")
        self.env[name] = current - 1
        return self.env[name]

    def ternary_logic(self, tree: Any) -> RuntimeValue:
        condition = self.visit(tree.children[0])
        if condition: return self.visit(tree.children[1])
        else: return self.visit(tree.children[2])

    def array(self, tree: Any) -> RuntimeValue:
        elements = []
        for child in tree.children:
            if child is None: continue
            val = self.visit(child)

            if isinstance(val, RangeObject): elements.extend(val.elements)
            else: elements.append(val)
        return ArrayObject(elements)

    def pair(self, tree: Any) -> RuntimeValue:
        key = str(tree.children[0])
        value = self.visit(tree.children[1])
        return key, value

    def dict(self, tree: Any) -> RuntimeValue:
        pairs = {}
        for i in tree.children:
            k, v = self.visit(i)
            pairs[k] = v
        return DictObject(pairs)

    def let_array(self, tree: Any) -> RuntimeValue:
        name, value = tree.children
        name = str(name)
        if name in self.const: raise TypeError(f"Variable '{name}' is constant!")
        val = self.visit(value)
        self.env[name] = val
        return val

    def arr_index(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        index = tree.children[1]
        array_index = self.visit(index)
        obj = self.search(name)
        if not isinstance(obj, ArrayObject): raise TypeError(f"Variable '{name}' isn't regular array!")
        if type(array_index) is not int: raise TypeError("Array index must be an integer")
        return obj[array_index]

    def let_dict(self, tree: Any) -> RuntimeValue:
        name, value = tree.children
        name = str(name)
        if name in self.const: raise TypeError(f"Variable '{name}' is constant!")
        val = self.visit(value)
        self.env[name] = val
        return val

    def obj_access(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        prop_name = str(tree.children[1])
        obj = self.search(name)

        if isinstance(obj, StructInstance): return obj.get_key(prop_name)
        elif isinstance(obj, DictObject): return obj.get(prop_name)
        raise TypeError(f"Variable '{name}' isn't a struct or object!")

    def obj_assignment(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        prop_name = str(tree.children[1])
        expr = tree.children[2]
        if name in self.const: raise TypeError(f"Variable '{name}' is constant!")
        obj = self.search(name)
        val = self.visit(expr)

        if isinstance(obj, StructInstance): return obj.set_key(prop_name, val)
        elif isinstance(obj, DictObject): return obj.set(prop_name, val)
        raise TypeError(f"Variable '{name}' isn't a struct or object!")

    def arg_base(self, tree: Any) -> RuntimeValue: return self.search("@")
    def arg_base_index(self, tree: Any) -> RuntimeValue:
        index = int(tree.children[1])
        arr = self.search("@")
        if not isinstance(arr, ArrayObject): raise TypeError("Symbol '@' isn't a valid array!")
        return arr[index]

    def arg_base_negative_index(self, tree: Any) -> RuntimeValue:
        index = -int(tree.children[2])
        arr = self.search("@")
        if not isinstance(arr, ArrayObject): raise TypeError("Symbol '@' isn't a valid array!")
        return arr[index]

    def expr_stmt(self, tree: Any) -> RuntimeValue: return self.visit(tree.children[0])
    def null_expr(self, tree: Any) -> RuntimeValue: return None

    def echo_stmt(self, tree: Any) -> RuntimeValue:
        values = [self.visit(i) for i in tree.children]
        formatted: list[str] = []
        for v in values:
            if isinstance(v, RangeObject): formatted.append(" ".join(map(str, v.elements)))
            elif v is True: formatted.append("true")
            elif v is False: formatted.append("false")
            elif v is None: formatted.append("null")
            else: formatted.append(str(v))
        print(*formatted)
        return values

    def return_stmt(self, tree: Any) -> RuntimeValue:
        value = self.visit(tree.children[0])
        raise ReturnSignal(value)

    def if_stmt(self, tree: Any) -> RuntimeValue:
        condition = self.visit(tree.children[0])
        if condition: return self.visit(tree.children[1])
        elif len(tree.children) > 2 and tree.children[2] is not None:
            return self.visit(tree.children[2])
        return None

    def block(self, tree: Any) -> RuntimeValue:
        result = None
        for child in tree.children: result = self.visit(child)
        return result

    def for_stmt(self, tree: Any) -> RuntimeValue:
        condition, body = tree.children
        result = None
        while self.visit(condition):
            try: result = self.visit(body)
            except ContinueSignal: continue
            except BreakSignal: break
        return result

    def typedef_stmt(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        value = self.visit(tree.children[1])
        self.typedefs[name] = value
        return value

    def typed_register(self, tree: Any) -> RuntimeValue:
        type_name = str(tree.children[0])
        var = str(tree.children[1])
        if var in self.const: raise TypeError(f"Variable '{var}' is constant!")
        if var in self.env: raise NameError(f"Variable '{var}' has already been declared!")

        if type_name in self.typedefs and isinstance(self.typedefs[type_name], StructObject):
            struct_def = self.typedefs[type_name]
            instance = StructInstance(struct_def)

            self.env[var] = instance
            return instance

        if len(tree.children) > 2 and tree.children[2] is not None:
            val = self.visit(tree.children[2])
        else: val = None

        if type_name not in self.typedefs: raise TypeError(f"Unknown type '{type_name}'")
        self.env[var] = val
        return val

    def typed_default_register(self, tree: Any) -> RuntimeValue:
        type_name = str(tree.children[0])
        var = str(tree.children[1])

        if type_name not in self.typedefs: raise NameError(f"Undefined type '{type_name}'")
        default = self.typedefs[type_name]
        if isinstance(default, StructObject):
            instance = StructInstance(default)
            self.env[var] = instance
            return instance
        if default is None:
            raise TypeError(f"Cannot initialize variable '{var}': default value from '{type_name}' is null/empty!")

        self.env[var] = default
        return default

    def struct_stmt(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        body = tree.children[1:]
        struct_obj = StructObject(name, body, self)

        self.typedefs[name] = struct_obj
        self.env[name] = struct_obj
        return struct_obj

    def break_stmt(self, tree: Any) -> RuntimeValue: raise BreakSignal()
    def continue_stmt(self, tree: Any) -> RuntimeValue: raise ContinueSignal()

    def execute_external(self, path: Path) -> None:
        if not hasattr(self, 'loaded_modules'): self.loaded_modules = set()
        resolved = path.resolve()
        if resolved in self.loaded_modules: return

        self.loaded_modules.add(resolved)
        source = path.read_text(encoding="utf-8")
        tree = parser.parse(source)

        sub_env = Environment(path.parent, [])
        sub_env.env = self.env

        sub_env.loaded_modules = self.loaded_modules
        sub_env.visit(tree)

    def reg_func(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        param = tree.children[1]
        body = tree.children[2]

        params = []
        default = {}
        is_rest = False

        if param and hasattr(param, "children"):
            for item in param.children:
                if item is None: continue
                if hasattr(item, "data") and item.data == "param_with_default":
                    p_name = str(item.children[0])
                    params.append(p_name)
                    if len(item.children) > 1: default[p_name] = item.children[1]
                elif str(item) == "...":
                    is_rest = True
                    params.append("...")
        elif param is not None: params.append(str(param))

        func_obj = FunctionObject(name, params, body, self, defaults=default, is_rest=is_rest)
        self.env[name] = func_obj
        return func_obj

    def search_func(self, name: str) -> FunctionObject:
        if name not in self.env: raise NameError(f"Function {name} not found!")
        obj = self.env[name]
        if not isinstance(obj, FunctionObject):
            raise TypeError(f"Variable {name} isn't regular function!")
        return obj

    def func_call(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])

        if name in self.env and isinstance(self.env[name], PythonObject):
            py_obj = self.env[name]
            exprs = tree.children[1:] if len(tree.children) > 1 else []
            values = [self.visit(args) for args in exprs if args is not None]
            return py_obj.func(*values)

        obj = self.search_func(name)

        exprs = tree.children[1:] if len(tree.children) > 1 else []
        passed_values = [self.visit(args) for args in exprs if args is not None]

        local_env = Environment(self.source_dir, cli_args=[], project_root=self.root)
        local_env.env = dict(obj.closure.env)
        local_env.const = set(obj.closure.const)
        local_env.typedefs = dict(obj.closure.typedefs)
        local_env.packages = self.packages

        params = obj.param
        has_rest = getattr(obj, "is_rest", False)
        defaults = getattr(obj, "defaults", {})

        if has_rest:
            fixed_params = [p for p in params if p != "..."]
            fixed_count = len(fixed_params)

            for i, p_name in enumerate(fixed_params):
                if i < len(passed_values): local_env.env[p_name] = passed_values[i]
                elif p_name in defaults: local_env.env[p_name] = local_env.visit(defaults[p_name])
                else: raise TypeError(f"Function '{name}' missing required argument '{p_name}'!")

            rest_vals = passed_values[fixed_count:]
            local_env.env["..."] = ArrayObject(rest_vals)
        else:
            val_idx = 0

            for p_name in params:
                if val_idx < len(passed_values):
                    local_env.env[p_name] = passed_values[val_idx]
                    val_idx += 1
                elif p_name in defaults: local_env.env[p_name] = local_env.visit(defaults[p_name])
                else: raise TypeError(f"Function '{name}' missing argument for '{p_name}'!")

            if val_idx < len(passed_values):
                raise TypeError(f"Function '{name}' expects {len(params)} arguments, got {len(passed_values)}!")

        try: return local_env.visit(obj.block)
        except ReturnSignal as ret: return ret.value

    def const_stmt(self, tree: Any) -> RuntimeValue:
        name = str(tree.children[0])
        if name in self.env:
            raise NameError(f"Variable '{name}' has already been declared!")
        value = self.visit(tree.children[1])
        self.const.add(name)
        self.env[name] = value
        return value

    def const_alias_stmt(self, tree: Any) -> RuntimeValue:
        alias = str(tree.children[0])
        name = str(tree.children[1])

        if alias not in self.typedefs and alias not in self.env:
            raise TypeError(f"Unknown type/alias '{alias}'")
        if name in self.env: raise NameError(f"Variable '{name}' have been declarated before!")

        if len(tree.children) > 2 and tree.children[2] is not None: value = self.visit(tree.children[2])
        else: value = self.typedefs.get(alias, self.env.get(alias, None))

        self.const.add(name)
        self.env[name] = value
        return value

    def import_stmt(self, tree: Any) -> RuntimeValue:
        parts = [str(child) for child in tree.children]

        if len(parts) == 1:
            global_module = self.root / "lib" / f"{parts[0]}.own"
            if global_module.is_file(): return self.reload(global_module, parts[0])

        current_path = self.source_dir

        for i, part in enumerate(parts):
            folder = current_path / part
            file = current_path / f"{part}.own"

            if folder.is_dir(): current_path = folder
            elif file.is_file():
                target = file
                if i < len(parts) - 1: raise ImportError(f"Cannot revolved path: '{part}' is a file, not a directory!")
                return self.reload(target, parts[-1])
            else:
                direct = current_path / part
                if direct.is_file(): return self.reload(direct, part)
                raise ImportError(f"Package or module '{'.'.join(parts[:i+1])}' not found!")

    def reload(self, path: Path, module_alias: str) -> 'Environment':
        resolved_path = path.resolve()

        if resolved_path in self._module_cache:
            module_env = self._module_cache[resolved_path]
        else:
            source = resolved_path.read_text(encoding="utf-8")
            tree = parser.parse(source)

            module_env = Environment(resolved_path.parent, [], self.root)
            initial_env = dict(module_env.env)
            module_env.visit(tree)

            module_env.exports = {
                name: value
                for name, value in module_env.env.items()
                if name not in initial_env or value is not initial_env[name]
            }

            self._module_cache[resolved_path] = module_env
        self.env.update(module_env.exports)
        return module_env

    def concat_stmt(self, tree: Any) -> RuntimeValue:
        values = []

        for child in tree.children:
            if child.type == "ESCAPED_STRING":
                val = str(child)[1:-1]
            else:
                name = str(child)
                val = self.search(name)
                val = str(val) if val is not None else ""

            values.append(str(val))
        return "".join(values)

parser = Lark(
    GRAMMAR.read_text(encoding="utf-8"),
    parser='earley'
)

def version():
    base_dir = Path(__file__).resolve().parent
    changelog_path = base_dir / "CHANGELOG.txt"

    if not changelog_path.is_file(): changelog_path = base_dir.parent / "CHANGELOG.txt"
    if not changelog_path.is_file(): return "1.0.0"

    content = changelog_path.read_text(encoding="utf-8").strip()
    if not content: return "1.0.0"

    for line in reversed(content.splitlines()):
        clean = line.strip()
        if re.match(r"^(?:Own\s+)?\d+\.\d+\.\d+\b", clean, re.IGNORECASE):
            return clean
    return "1.0.0"

VERSION = version()

def helpme():
    print("usage: own [-mf] <file1> [file2] ...\n")
    print(f"{VERSION}")

def main() -> None:
    args = sys.argv[1:]

    if not args:
        helpme()
        return

    if args[0] == "-mf":
        file_paths = args[1:]
        if not file_paths:
            print("Error: No files specified after -mf!")
            return

        base_dir = Path(file_paths[0]).parent
        env = Environment(base_dir, cli_args=[], project_root=base_dir)

        for file_path in file_paths:
            target = Path(file_path)
            if not target.is_file():
                print(f"Error: File {target} not found!")
                continue

            if target.suffix != ".own":
                print(f"Error: File {target} isn't a valid '.own' file!")
                continue

            source = target.read_text(encoding="utf-8")
            tree = parser.parse(source)
            env.visit(tree)

    else:
        file_path = args[0]
        target = Path(file_path)

        if not target.is_file():
            print(f"Error: File {target} not found!")
            return

        cli_args = [sys.argv[0], file_path] + args[1:]
        env = Environment(target.parent, cli_args=cli_args, project_root=target.parent)
        source = target.read_text(encoding="utf-8")
        tree = parser.parse(source)
        env.visit(tree)

if __name__ == "__main__":
    main()