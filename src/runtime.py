import os, shutil, builtins
from pathlib import Path
import uuid, subprocess
import socket, getpass

class SystemError(Exception): pass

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

class OS:
    def mkdir(self, name, *args, **kwargs): Path(name).mkdir(exist_ok=True, *args, **kwargs)
    def rmdir(self, name, *args, **kwargs): shutil.rmtree(name, *args, **kwargs)

    def touch(self, name, *args, **kwargs): Path(name).touch(exist_ok=True, *args, **kwargs)
    def rmfile(self, name, *args, **kwargs): Path(name).unlink(missing_ok=True, *args, **kwargs)

    def write(self, name, content):
        with open(name, "w") as f: f.write(content)

    def read(self, name):
        with open(name, "r") as f: return f.read()

    def chdir(self, loc):
        try:
            os.chdir(loc)
            print(os.getcwd())
        except FileNotFoundError: print("Folder not found!")
        except PermissionError: print("Dont have any permission!")

    def listdir(self, loc="."):
        items = os.listdir(loc)
        for i in items: print(i)

    def move(self, old, new):
        c = Path(old)
        if c.exists(): shutil.move(old, new)
        else: print(f"Path not found! {old} -> {new}")

    def rename(self, old, new):
        if Path(old).exists(): Path(old).rename(new)
        else: print(f"Path not found to rename! {old} -> {new}")

    def copy(self, old, new):
        c = Path(old)

        if c.exists():
            if c.is_file(): shutil.copy2(old, new)
            if c.is_dir(): shutil.copytree(old, new)
        else: print(f"Path not found! {old} -> {new}")

    def exists(self, path):
        if not Path(path).exists():
            print(f"Path {path} not found!")
            return False
        return True

    def pwd(self): return os.getcwd()
    def home(self): return Path.home()

def error(message): raise SystemError(message)
def append(data, content):
    if Path(data).is_file() and Path(data).exists():
        with open(data, "a") as f: f.write(content)
    elif isinstance(data, str):
        pass
    else: error(f"{data} isn't file or string")

class IO:
    def print(self, *args, **kwargs):
        formatted_args = [convert(arg) for arg in args]
        builtins.print(*formatted_args, **kwargs)

    def input(self, prompt=""): return builtins.input(prompt)

    def system(self, command, *args, **kwargs):
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                check=True,
                *args, **kwargs
            )
            return result.stdout.strip()

        except subprocess.CalledProcessError as e:
            err = e.stderr.strip() if e.stderr else str(e)
            error(f"Command failed: {err}")
            return None

class String:
    def uuid(self): return uuid.uuid4()
    def search(self, string, keyword): return keyword in string
    def matching(self, string, keyword): return string.find(keyword)

    def len(self, string): return int(len(string))
    def strip(self, string): return string.strip()
    def lower(self, string): return string.lower()

    def upper(self, string): return string.upper()
    def split(self, string, delimeters): return string.split(delimeters)
    def join(self, array, delimeters): return delimeters.join(array)

class Network:
    def getuser(self): return getpass.getuser()
    def getip(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        target = ("1.1.1.1", 80)

        try:
            sock.connect(target)
            return sock.getsockname()[0]
        finally:
            sock.close()

    def start(self, port):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            server.bind((self.getip(), port))
            server.listen()
            return server
        except OSError:
            server.close()
            raise
    
    def close(self, server):
        server.close()
        return True
    
    def connect(self, host, port):
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        try:
            client.connect((host, port))
            return client
        except OSError:
            client.close()
            raise
    
    def disconnect(self, connection):
        connection.close()
        return True

    def timeout(self, connection, sec):
        connection.settimeout(sec)
        return True

    def listen(self, server):
        connection, addr = server.accept()
        return connection

    def wait(self, connection):
        data = connection.recv(4096)
        if not data: return None
        return data.decode("utf-8")