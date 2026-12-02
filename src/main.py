from lark import Lark, Tree, Token
from lark.visitors import Interpreter
from pathlib import Path
import sys, inspect, runtime

def load_lib(env):
    for name, cls in inspect.getmembers(runtime, inspect.isclass):
        if cls.__module__ != runtime.__name__: continue
        instance = cls()

        for func_name, func in inspect.getmembers(instance, callable):
            if func_name.startswith("_"): continue
            env.set(func_name, func)

class SymbolTable:
    def __init__(self):
        self.env = {}

    def set(self, name, value): self.env[name] = value
    def get(self, name): return self.search(name)

    def search(self, name):
        if name not in self.env:
            raise Error(f"Variable '{name}' doesn't register yet")
        return self.env[name]

    def update(self, name, n_v):
        if name not in self.env:
            raise NameError(f"Variable '{name}' doesn't register yet!")
        self.env[name] = n_v

class Error(Exception): pass
class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass

def convert(value):
    if value is True: return "true"
    elif value is False: return "false"
    elif value is None: return "null"

    if isinstance(value, str): return str(value)
    if isinstance(value, list):
        items = [convert(i) for i in value]
        return f"{', '.join(items)}"

    if isinstance(value, dict):
        items = [f'"{k}": {convert(v)}' for k, v in value.items()]
        return f"{{{', '.join(items)}}}"

    return str(value)

class Environment(Interpreter):
    def __init__(self, env=None):
        self.env = env if env is not None else SymbolTable()
        self.depth = 0

    def __default__(self, tree: Tree):
        raise Error(f"Unhandled tree node: {tree.data}")

    def start(self, tree: Tree):
        result = None
        for i in tree.children: result = self.visit(i)
        return convert(result)

    def init(self, tree: Tree): return self.visit(tree.children[0])
    def assignment(self, tree: Tree): return self.visit(tree.children[0])

    def assign(self, tree: Tree):
        name = str(tree.children[0])
        op = tree.children[1]
        val = tree.children[2]
        current = self.env.search(name)

        match op:
            case "+=": n_v = current + val
            case "-=": n_v = current - val
            case "*=": n_v = current * val
            case "/=": n_v = current / val
            case "%=": n_v = current % val
            case "**=": n_v = current ** val
            case _: n_v = val

        self.env.update(name, n_v)
        return n_v

    def ternary_op(self, tree: Tree):
        if len(tree.children) == 1: return self.visit(tree.children[0])
        condition = self.visit(tree.children[0])

        if condition: return self.visit(tree.children[1])
        else: return self.visit(tree.children[2])

    def or_op(self, tree: Tree):
        left = self.visit(tree.children[0])

        for i in range(1, len(tree.children), 2):
            right = self.visit(tree.children[i + 1])
            if not isinstance(left, bool) and not isinstance(right, bool):
                raise Error("Logical Operators require boolean values!")
            left = left or right

        return left

    def and_op(self, tree: Tree):
        left = self.visit(tree.children[0])

        for i in range(1, len(tree.children), 2):
            right = self.visit(tree.children[i + 1])
            if not isinstance(left, bool) and not isinstance(right, bool):
                raise Error("Logical Operators require boolean values!")
            left = left and right

        return left

    def comp(self, tree: Tree):
        if len(tree.children) == 1: return self.visit(tree.children[0])
        left = self.visit(tree.children[0])
        op = str(tree.children[1])
        right = self.visit(tree.children[2])

        match op:
            case "==": return left == right
            case "!=": return left != right
            case "<=": return left <= right
            case ">=": return left >= right
            case "<": return left < right
            case ">": return left > right

    def range_op(self, tree: Tree):
        if len(tree.children) == 1: return self.visit(tree.children[0])
        start = self.visit(tree.children[0])
        end = self.visit(tree.children[2])
        return list(range(start, end))

    def add_sub(self, tree: Tree):
        val = self.visit(tree.children[0])
        i = 1 # default value

        while i < len(tree.children) - 1:
            op = str(tree.children[i])
            right = self.visit(tree.children[i + 1])

            match op:
                case "+": val += right
                case "-": val -= right
            i += 2

        return val

    def mul_div(self, tree: Tree):
        val = self.visit(tree.children[0])
        i = 1 # default value

        while i < len(tree.children) - 1:
            op = str(tree.children[i])
            right = self.visit(tree.children[i + 1])

            match op:
                case "*": val *= right
                case "/": val /= right
                case "%": val %= right
            i += 2

        return val

    def power(self, tree: Tree):
        if len(tree.children) == 1: return self.visit(tree.children[0])
        left = self.visit(tree.children[0])
        right = self.visit(tree.children[2])
        return left ** right

    def not_op(self, tree: Tree):
        if not isinstance(self.visit(tree.children[0]), bool):
            raise Error("Logical operators require boolean values!")
        return not self.visit(tree.children[0])

    def unary_op(self, tree: Tree): return self.visit(tree.children[1])

    def var(self, tree: Tree):
        name = str(tree.children[0])
        return self.env.search(name)

    def parts(self, tree: Tree):
        part = tree.children[0]
        if isinstance(part, Token): return str(part)
        return self.visit(part)

    def number(self, tree: Tree): return int(str(tree.children[0]))
    def string(self, tree: Tree):
        result = []

        for part in tree.children:
            if isinstance(part, Token): result.append(str(part))
            else:
                value = self.visit(part)

                match value:
                    case True: value = "true"
                    case False: value = "false"
                    case None: value = "null"

                result.append(str(value))
        return "".join(result)

    def array(self, tree: Tree): return [self.visit(i) for i in tree.children]
    def interpolared(self, tree: Tree): return self.visit(tree.children[0])
    def true_val(self, tree: Tree): return convert(True)

    def false_val(self, tree: Tree): return convert(False)
    def group(self, tree: Tree): return self.visit(tree.children[0])
    def null_val(self, tree: Tree): return convert(None)

    def pair(self, tree: Tree):
        key = str(tree.children[0])
        value = self.visit(tree.children[1])

        if isinstance(key, Token):
            key = str(key)
            if key.startswith('"'): key = key[1:-1]

        return key, value

    def obj(self, tree: Tree):
        return {
            key: value
            for key, value in (
                self.visit(pair)
                for pair in tree.children
            )
        }

    def object_access(self, tree: Tree):
        obj = self.visit(tree.children[0])
        key = str(tree.children[1])

        if not isinstance(obj, dict): raise Error("Object access requires an object!")
        if key not in obj: raise Error(f"Undefined object key '{key}'!")
        return obj[key]

    def function_call(self, tree: Tree):
        func = self.visit(tree.children[0])
        args = []

        if len(tree.children) > 1 and tree.children[1] is not None:
            args = [self.visit(arg) for arg in tree.children[1].children]

        if not callable(func): raise Error("Value is not callable")
        return func(*args)

    def data_stmt(self, tree: Tree):
        val = self.visit(tree.children[-1])
        for i in tree.children[:-1]:
            self.env.set(str(i), val)
        return val

    def if_stmt(self, tree: Tree):
        condition = self.visit(tree.children[0])
        if not isinstance(condition, bool):
            raise Error("IF condition must be a boolean")

        if condition:
            result = None
            for i in tree.children[1:]:
                result = self.visit(i)
            return result

        return None

    def break_stmt(self, tree: Tree):
        if self.depth == 0: raise Error("'break' must be inside a for loop")
        raise BreakSignal()

    def continue_stmt(self, tree: Tree):
        if self.depth == 0: raise Error("'continue' must be inside a for loop")
        raise ContinueSignal()

    def for_stmt(self, tree: Tree):
        condition = tree.children[0]
        body = tree.children[1:]
        self.depth += 1

        try:
            while True:
                result = self.visit(condition)
                if not isinstance(result, bool):
                    raise Error("For condition must be a boolean")
                if not result: break

                try:
                    for i in body: self.visit(i)
                except BreakSignal: break
                except ContinueSignal: continue

        finally: self.depth -= 1
        return None

script_dir = Path(__file__).resolve().parent
grammer = script_dir / "grammer.lark"

with open(grammer, "r") as file: config = file.read()
parser = Lark(config, parser='lalr')

interpreter = Environment()
load_lib(interpreter.env)

class Version:
    def __init__(self, number, des):
        self.number = number
        self.des = des

    def version(self): return f"{self.des} : v{self.number}"

version = [
    Version("1.0", "Born"),
    Version("1.1", "Tool and Documentation"),
    Version("2.0", "Core Expansion"),
    Version("2.1", "Archive and Transfer")
]

def main():
    if len(sys.argv) < 2:
        print("usage: own <files>")
        print(version[-1].version())
        return

    cmd = Path(sys.argv[1])

    if cmd.exists():
        if cmd.is_file() and not cmd.is_dir():
            if cmd.suffix == ".own":
                with open(cmd, "r") as f: conf = f.read()
                tree = parser.parse(conf)

                try: interpreter.visit(tree)
                except Error as e: print(f"\033[91mError\033[0m : {e}")
            else:
                raise Error(f"Must be using .own extension! {cmd}")
        else:
            raise Error(f"Path {str(cmd)} isn't file!")
    else:
        raise Error(f"Path '{str(cmd)}' doesn't exists!")

if __name__ == "__main__":
    main()