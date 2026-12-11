# Own Language
made by `Codingmc8` using `Python3` + `Lark`

## Setup

### Requirement
* `lark`
* `Python3.8+`

### installing dependencies
```bash
pip install lark
```
or
```bash
pip install -r requirements.txt
```

### How to use ?
1. **Single file**
```bash
own myfile.own
```

2. **Multi files**
```bash
own -mf myfile.own main.own
```

3. **CLI access** : say hi to `@2`
```bash
own myfile.own alex
```

## Update 1.0.0
``` txt
- added 13 keyword
- added argument input using @
- added math operators and math expression
- added support for int, string, boolean and null data type
- added array and object support
- simple command line information
```

## Update 1.0.1
```txt
- added import system (FFI method)
- now only support stdos for manage file or folder
- simple package system
```

## Update 1.0.2
```txt
- added typedef syntax
- added ternary operators
- update for, func, if system
- removed import system
```

## Update 1.0.3
```txt
- added const syntax
```

## Update 1.0.4
```txt
- added struct syntax
```

## Update 1.0.5
```txt
- added import syntax
- added ++ and --
```

## Update 1.0.6
```txt
- added sysinfo library
- added uuid library
- added basic os management library
```

## Update 2.0.0
```txt
- remove sysinfo library
- expand os management / filesystem library
- expand uuid library
- added 48 runtime library
```

## Update 2.0.1
```txt
- added regex()
- added escaped character
- remove print() and input()
- change 'func' keyword to 'function'
- change how ArrayObject work
- fix some bugs
- polish README.md
```

## Update 2.0.2
```txt
- fix bugs
```

## Example
### echo
```
echo "Hello, World"
echo "Hello:", @1

let x = "Hello"
echo x, "World"
```

### let
```
let empty
let number = 10
let string = "Hello, World"

let boolean = true
let array = [number, string, boolean]
let object = {all: array}
let range = [1..5]

// with ++
let eleven = number++

// with --
let ten = eleven--
```

### const
**basic const**
```
// with value
const say = "Hello, World"
```

**with default value**
```
typedef RangeMe : 10 ^ 2
const RangeMe me
```

**with change value**
```
typedef RangeMe : 10 ^ 2
const RangeMe me = 10 ^ 3
```

**error const**
```
// its error! null value
const my

// its error! update value is not allowed
const me = 20
me = 10
```

### for & if & else & break & continue
**print out number 0-3**
```
let i = 0
for (i < 3){
    echo i
    i += 1
}
```

**loop 0-n**
```
let running = true
let i = 0

for (running) {
    echo i
    i += 1
}
```

**repeat until number 10**
```
let running = true
let i = 0

for (running) {
    echo i
    i += 1

    if (i == 10) {
        break
    } else {
        continue
    }
}
```

**one line for if else**
```
let running = true
let i = 0

for(running) {
    let max = (i == 10) ? 10 : i
    echo max

    i += 1
    if(i >= 10) running = false
}
```

### function & return
**no param**
```
function hi() {
    echo "Hi"
}
```

**with parameter**
```
function hi_param(name) {
    echo "Hi", name
}
```

**with argument input**
```
function hi_input() {
    echo "Hi", @1
}
```

**with return and parameter**
```
function hi_ret_param(name) {
    return "Hi", name
}
```

**with default parameter**
```
function hi_default(name="Alex") {
    return name
}
```

**with expression param**
```
function hi_expr(value = 1 ? 1 : 0) {
    return value
}
```

**with one line code, for example... i write hi_default()**
```
function hi_default(name="Alex") return name
```

### typedef
```
typedef Number : 1
typedef String : "Hello, World"
typedef Boolean : true

typedef Home : home()
typedef Range : 1..5
```

**for interpolared string**
```
// information about home workspace
typedef Home : home()

Home homie
typedef I_String : "Welcome ${homie}"
```

### struct
**struct declaration and struct access**
```
// declaration
struct Point {
    let point = 0

    function getScore(score) {
        let p = score ? score += 1 : score -= 1
        echo p
    }
}

// access
Point p

p.point = 10
p.getScore(p.point)
```

### Comment & Multi-Comment
```
// this is comment

/* this is multi-comment */
```

### Expression symbols
* **Arithmetic**: `+`, `-`, `*`, `/`, `^` (exponentiation)
* **Assignment**: `=`, `+=`, `-=`, `*=`, `/=`, `^=`
* **Comparison**: `==`, `!=`, `<`, `>`, `<=`, `>=`
* **Logical**: `&&` (AND), `||` (OR), `!` (NOT)
* **Ternary**: `?`, `:`
* **Escaped Char**: `\n` `\t` `\r` `\\` `\"` `\'`

## Standard Library
| Std                   | String                    | Network                         | OS Management                   | Random                              | Archive                             |
| --------------------- | ------------------------- | ------------------------------- | ------------------------------- | ----------------------------------- | ----------------------------------- |
| append(data, content) | get(content, keyword)     | getuser ()                      | mkdir(file*)                    | uuid()                              | extract(archive_path, destination)  |
| error(message)        | search(string, keyword)   | getip()                         | rmdir(file*)                    | random(length)                      |                                     |
| import(pypath)        | matching(string, keyword) | start(port)                     | touch(file*)                    | randint(length)                     |                                     |
| exit(status)          | len(string)               | close(server)                   | rmfile(file*)                   | choice(array_or_string_data, range) |                                     |
| system(command*)      | strip(string)             | connect(host, port)             | write(name, content)            |                                     |                                     |
|                       | upper(string)             | disconnect(connection)          | read(file)                      |                                     |                                     | 
|                       | split(string, delimeters) | timeout(connection, seconds)    | move(old_path, new_path)        |                                     |                                     |
|                       | join(string, delimeters)  | listen(server)                  | rename(old_name, new_name)      |                                     |                                     |
|                       | regex(keyword, string)    | wait(connection)                | copy(old_path, new_path)        |                                     |                                     |
|                       |                           | request(server, data)           | exists(path)                    |                                     |                                     |
|                       |                           | response(request_data, data)    | pwd()                           |                                     |                                     |
|                       |                           | upload(request_data, data)      | home()                          |                                     |                                     |
|                       |                           | download(resource, destination) | chdir(location)                 |                                     |                                     |
|                       |                           |                                 | listdir(location)               |                                     |                                     |
|                       |                           |                                 | load(file_name)                 |                                     |                                     |
|                       |                           |                                 |                                 |                                     |                                     |

## Support
- `int`, `string`, `boolean`, `null`, `range` data type
- support custom datatype
- `.own` extension
- argument input using `@` symbols
- `array` and `object` access

## Notes
* this language use `0-based-indexing`
* not support `float` data type
* support one line code for `if` `else` `function` and `for`
* `struct` only support `struct`, `function`, `typedef`, `let` and `const`
* use @2 for argument number 1, because :
    - @0 : software name
    - @1 : file name
    - @2 : first argument