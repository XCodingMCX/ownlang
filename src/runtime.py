import os, shutil, builtins
from pathlib import Path
import uuid, subprocess
import socket, getpass
import json, urllib.request
import tomllib, random
import string, zipfile
import tarfile, sys
import importlib.util, re
from typing import Any, Callable, TypeAlias

RuntimeValue: TypeAlias = Any

class SystemError(Exception): pass
def ignore(func):
    func._ignore_ = True
    return func

@ignore
def convert(value: RuntimeValue) -> str:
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
    def mkdir(self, name: str | os.PathLike[str], *args: Any, **kwargs: Any) -> None: Path(name).mkdir(exist_ok=True, *args, **kwargs)
    def rmdir(self, name: str | os.PathLike[str], *args: Any, **kwargs: Any) -> None: shutil.rmtree(name, *args, **kwargs)

    def touch(self, name: str | os.PathLike[str], *args: Any, **kwargs: Any) -> None: Path(name).touch(exist_ok=True, *args, **kwargs)
    def rmfile(self, name: str | os.PathLike[str], *args: Any, **kwargs: Any) -> None: Path(name).unlink(missing_ok=True, *args, **kwargs)

    def write(self, name: str | os.PathLike[str], content: str) -> None:
        with open(name, "w") as f: f.write(content)

    def read(self, name: str | os.PathLike[str]) -> str:
        with open(name, "r") as f: return f.read()

    def chdir(self, loc: str | os.PathLike[str]) -> None:
        try:
            os.chdir(loc)
            print(os.getcwd())
        except FileNotFoundError: print("Folder not found!")
        except PermissionError: print("Dont have any permission!")

    def listdir(self, loc: str | os.PathLike[str] = ".") -> None:
        items = os.listdir(loc)
        for i in items: print(i)

    def move(self, old: str | os.PathLike[str], new: str | os.PathLike[str]) -> None:
        c = Path(old)
        if c.exists(): shutil.move(old, new)
        else: print(f"Path not found! {old} -> {new}")

    def rename(self, old: str | os.PathLike[str], new: str | os.PathLike[str]) -> None:
        if Path(old).exists(): Path(old).rename(new)
        else: print(f"Path not found to rename! {old} -> {new}")

    def copy(self, old: str | os.PathLike[str], new: str | os.PathLike[str]) -> None:
        c = Path(old)

        if c.exists():
            if c.is_file(): shutil.copy2(old, new)
            if c.is_dir(): shutil.copytree(old, new)
        else: print(f"Path not found! {old} -> {new}")

    def exists(self, path: str | os.PathLike[str]) -> bool:
        if not Path(path).exists():
            print(f"Path {path} not found!")
            return False
        return True

    def load(self, name: str | os.PathLike[str]) -> str | None:
        if Path(name).exists():
            with open(name, "r") as f: return f.read()
        else: print(f"File {name} not found!")

    def pwd(self) -> str: return os.getcwd()
    def home(self) -> Path: return Path.home()

def error(message: str) -> None: raise SystemError(message)
def append(data: str | os.PathLike[str], content: str) -> str | None:
    if Path(data).is_file() and Path(data).exists():
        with open(data, "a") as f: f.write(content)
    elif isinstance(data, str):
        return data + content
    else:
        error(f"{data} isn't file or string")
    return None
def exit(status: int = 0) -> None: sys.exit(status)

def import_module(file_path):
    cleaned_path = re.sub(r'[\"\'`\s]', '', str(file_path))
    if not cleaned_path.endswith(".py"): cleaned_path += ".py"
        
    target = Path(cleaned_path)
    if not target.exists():
        current_dir_target = Path(__file__).resolve().parent / cleaned_path
        if current_dir_target.exists(): target = current_dir_target
        else: raise SystemError(f"Module not found: {cleaned_path}")
        
    try:
        module_name = target.stem
        spec = importlib.util.spec_from_file_location(module_name, target.resolve())
        if spec is None or spec.loader is None:
            raise SystemError(f"Invalid module file: {cleaned_path}")
            
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        
        return {
            key: value
            for key, value in vars(module).items()
            if not key.startswith("_") and callable(value)
        }
    except Exception as e:
        raise SystemError(f"Failed to import module '{cleaned_path}': {e}")

def system(command: str | list[str], *args: Any, **kwargs: Any) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            check=True,
            *args, **kwargs
        )
        return result.stdout.strip()

    except subprocess.CalledProcessError as e:
        err = e.stderr.strip() if e.stderr else str(e)
        error(f"Command failed: {err}")
        return None

class String:
    def search(self, string: str, keyword: str) -> bool: return re.search(keyword, string, re.MULTILINE) is not None
    def matching(self, string: str, keyword: str) -> int: return string.find(keyword)

    def len(self, string: str) -> int: return int(len(string))
    def strip(self, string: str) -> str: return string.strip()
    def lower(self, string: str) -> str: return string.lower()

    def upper(self, string: str) -> str: return string.upper()
    def split(self, string: str, delimeters: str | None = None) -> list[str]: return string.split(delimeters)
    def join(self, array: list[Any], delimeters: str = "") -> str:
        if not isinstance(array, (list, tuple)):
            raise TypeError("join() expects an array")
        return delimeters.join(str(item) for item in array)

    def get(self, content: str, keyword: str) -> RuntimeValue:
        try:
            json_parse = json.loads(content)
            if isinstance(json_parse, dict) and keyword in json_parse:
                return json_parse[keyword]
            elif isinstance(json_parse, list): return json_parse
        except json.JSONDecodeError:
            pass

        try:
            toml_parse = tomllib.loads(content)
            if keyword in toml_parse: return toml_parse[keyword]

            for section, values in toml_parse.items():
                if keyword == section: return values
                if isinstance(values, dict) and keyword in values: return values[keyword]
        except Exception:
            pass

        return keyword

    def regex(self, keyword: str, string: str) -> str:
        result = re.search(keyword, string)
        return result.group(0) if result else ""

class Random:
    def uuid(self) -> str: return str(uuid.uuid4())
    def randint(self, length: int) -> str: return ''.join(random.choices(string.digits, k=int(length)))
    
    def random(self, length: int) -> str:
        char = string.ascii_letters + string.digits + string.punctuation
        return ''.join(random.choices(char, k=int(length)))

    def choice(self, data: str | list[Any] | tuple[Any, ...], range_obj: int | range) -> str | list[Any]:
        if not data:
            return "" if isinstance(data, str) else []
        if isinstance(range_obj, range):
            if len(range_obj) == 0:
                raise ValueError("choice range cannot be empty")
            count = random.choice(range_obj)
        else:
            count = int(range_obj)
        count = max(1, min(count, len(data)))
        selected = random.sample(list(data), count)
        if isinstance(data, str):
            return "".join(selected)
        return selected

class Network:
    def getuser(self) -> str: return getpass.getuser()
    def getip(self) -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        target = ("1.1.1.1", 80)

        try:
            sock.connect(target)
            return sock.getsockname()[0]
        finally:
            sock.close()

    def start(self, port: int) -> socket.socket:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            server.bind((self.getip(), port))
            server.listen()
            return server
        except OSError:
            server.close()
            raise
    
    def close(self, server: socket.socket) -> bool:
        server.close()
        return True
    
    def connect(self, host: str, port: int) -> socket.socket:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        try:
            client.connect((host, port))
            return client
        except OSError:
            client.close()
            raise
    
    def disconnect(self, connection: socket.socket) -> bool:
        connection.close()
        return True

    def timeout(self, connection: socket.socket, sec: float) -> bool:
        connection.settimeout(sec)
        return True

    def listen(self, server: socket.socket) -> socket.socket:
        connection, addr = server.accept()
        return connection

    def wait(self, connection: socket.socket) -> str | None:
        data = connection.recv(4096)
        if not data:
            return None
        return data.decode("utf-8")

    def request(self, server: str, data: RuntimeValue = None) -> dict[str, RuntimeValue]:
        print(f"Sending request to server {server} ....")
        if server.startswith("http://") or server.startswith("https://"):
            try:
                encode = json.dumps(data).encode("utf-8") if data else None
                req = urllib.request.Request(server, data=encode, method="POST" if data else "GET")

                with urllib.request.urlopen(req, timeout=5) as res:
                    return {
                        "status": "success",
                        "url": server,
                        "content": res.read().decode("utf-8")
                    }
                
            except Exception as e:
                return {
                    "status": "error", 
                    "content": str(e)
                }
        else:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)

                sock.connect((server, 80))
                if data: sock.sendall(data.encode("utf-8"))

                raw = sock.recv(4096)
                return {
                    "status": "success",
                    "content": raw.decode("utf-8") if raw else ""
                }
            except Exception as e:
                return {
                    "status": "error",
                    "content": str(e)
                }
            finally:
                sock.close()

    def response(self, request: dict[str, RuntimeValue] | None, data: RuntimeValue = None) -> RuntimeValue:
        print(f"Processing response for request {request} ....")
        if not request or request.get("status") == "error":
            if request and "socket" in request:
                print("Server disconnected")
                self.disconnect(request["socket"])
            return "error"
        
        server_output = data if data is not None else request.get("content")
        try: return json.loads(server_output)
        except: return server_output
    
    def download(self, resource: str, destination: str) -> str | None:
        Path(destination).mkdir(parents=True, exist_ok=True)

        if resource.endswith(".git") or "github.com" in resource:
            try:
                print("Cloning Git repository ....")
                subprocess.run(["git", "clone", resource, destination], check=True)
                print(f"Repository cloned successfully to: {destination}")
                return destination
            except subprocess.CalledProcessError as e:
                error(f"Error cloning repository: {e}")
                return None
        elif resource.startswith("http://") or resource.startswith("https://"):
            filename = resource.split("/")[-1] or "downloaded_file"
            filepath = os.path.join(destination, filename)

            try:
                print("Downloading data from server ....")
                urllib.request.urlretrieve(resource, filepath)
                print(f"File downloaded successfully: {filepath}")
                return filepath
            except Exception as e:
                print(f"Error downloading file: {e}")
                return None
        elif ":" in resource:
            try:
                print("Downloading file via SCP ....")
                subprocess.run(["scp", resource, destination], check=True)
                print(f"File downloaded successfully to: {destination}")
                return destination
            except subprocess.CalledProcessError as e:
                error(f"Error downloading file via SCP: {e}")
                return None
        else:
            error("Unsupported resource format. Please provide a valid URL, Git repository, or SCP path.")
            return None
    
    def upload(self, request_data: dict[str, RuntimeValue], data: RuntimeValue) -> str | bool | None:
        if not request_data or request_data.get("status") == "error":
            err_msg = request_data.get("content", "Unknown error") if request_data else "No request data"
            error(f"Upload cancelled due to request error: {err_msg}")
            return None

        print("Uploading data to server ....")

        target_file = None
        is_temp_zip = False
        payload_bytes = None

        if isinstance(data, str) and (os.path.isfile(data) or os.path.isdir(data)):
            path = Path(data)
            size = 0

            if path.is_file(): size = path.stat().st_size
            elif path.is_dir():
                for p in path.rglob('*'):
                    if p.is_file(): 
                        size += p.stat().st_size

            LIMIT = 4 * (1024 ** 3)
            target_file = data

            if size > LIMIT:
                zip_name = f"{path.name}.zip"
                print(f"Data size ({size / (1024**3):.2f} GB) exceeds 4GB! Compressing to ZIP...")

                with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    if path.is_file(): zipf.write(path, arcname=path.name)
                    elif path.is_dir():
                        for p in path.rglob('*'):
                            if p.is_file():
                                zipf.write(p, arcname=p.relative_to(path.parent))

                target_file = zip_name
                is_temp_zip = True
                print("ZIP compression completed.")
        else:
            if isinstance(data, (dict, list)): payload_bytes = json.dumps(data).encode("utf-8")
            else: payload_bytes = str(data).encode("utf-8")

        try:
            if "socket" in request_data and request_data["socket"]:
                sock = request_data["socket"]
                try:
                    if target_file:
                        file_size = os.path.getsize(target_file)
                        print(f"Sending file '{target_file}' ({file_size} bytes) via socket...")
                        with open(target_file, "rb") as f:
                            while True:
                                chunk = f.read(4096)
                                if not chunk: break
                                sock.sendall(chunk)
                    else:
                        print("Sending raw text data via socket...")
                        sock.sendall(payload_bytes)
                    print("Socket upload successful!")
                finally: sock.close()

            elif "url" in request_data and request_data["url"]:
                url = request_data["url"]
                print(f"Sending data via HTTP POST to URL: {url}...")

                if target_file:
                    with open(target_file, "rb") as f: file_bytes = f.read()
                    req = urllib.request.Request(url, data=file_bytes, method="POST")
                else: req = urllib.request.Request(url, data=payload_bytes, method="POST")

                with urllib.request.urlopen(req, timeout=10) as res:
                    response_content = res.read().decode("utf-8")
                    print("URL upload successful!")
                    return response_content
            else:
                error("Invalid upload destination (neither socket nor url found in request_data).")
        finally:
            if is_temp_zip and target_file and os.path.exists(target_file):
                try: os.remove(target_file)
                except: pass

        return True

class Archive:
    def extract(self, archive_path: str, destination: str) -> str | None:
        Path(destination).mkdir(parents=True, exist_ok=True)

        if archive_path.endswith(".zip"):
            try:
                print("Extracting ZIP archive ....")
                destination_path = Path(destination).resolve()
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    for member in zip_ref.infolist():
                        target = (destination_path / member.filename).resolve()
                        mode = (member.external_attr >> 16) & 0o170000
                        if target != destination_path and destination_path not in target.parents:
                            raise SystemError(f"Unsafe archive path: {member.filename}")
                        if mode == 0o120000:
                            raise SystemError(f"Symbolic links are not allowed in archives: {member.filename}")
                    zip_ref.extractall(destination_path)
                print(f"Archive extracted successfully to: {destination}")
                return destination
            except Exception as e:
                error(f"Error extracting ZIP archive: {e}")
                return None
        elif archive_path.endswith((".tar.gz", ".tgz", ".tar")):
            try:
                print("Extracting TAR archive ....")
                destination_path = Path(destination).resolve()
                with tarfile.open(archive_path, 'r:*') as tar_ref:
                    for member in tar_ref.getmembers():
                        target = (destination_path / member.name).resolve()
                        if target != destination_path and destination_path not in target.parents:
                            raise SystemError(f"Unsafe archive path: {member.name}")
                        if member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                            raise SystemError(f"Unsupported archive entry type: {member.name}")
                    tar_ref.extractall(destination_path)
                print(f"Archive extracted successfully to: {destination}")
                return destination
            except Exception as e:
                error(f"Error extracting TAR.GZ archive: {e}")
                return None
        else:
            error("Unsupported archive format. Please provide a .zip or .tar.gz file.")
            return None

    def archive(self, data, levels, output):
        pass