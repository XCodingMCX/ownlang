# Own lang
`small-languages` from someone who need to replace `bash` as scripting language.
made by `XCodingmcX` used `Python3.12` + `Lark` with some simple feature for automation task

## Syntaxs
- `data` --- for data storage support for `int` `string` `boolean` `function` `range` `object`
- `if` --- condition. support `boolean` `function` `object`
- `for` --- loop system with `while-style` but with `do-system`. support `boolean` `range` `function` `object`
- `break/continue` --- break or go to the next loop
- `true/false` --- boolean value
- `null` --- null value

## Standard Runtime Library
| Std                   | I/O               | String                      | Network                        | OS Management                |
| --------------------- | ----------------- | --------------------------- | ------------------------------ | ---------------------------- |
| append(data, content) | print(args*)       | uuid()                      | getuser()                      | mkdir(file*)                  |
| error(message)        | input(args)       | search(string, keyword)     | getip()                        | rmdir(file*)                  |
|                       | system(command*)   | matching(string, keyword)   | start(port)                    | touch(file*)                  |
|                       |                   | len(string)                 | close(server)                  | rmfile(file*)                 |
|                       |                   | strip(string)               | connect(host, port)            | write(name, content)         |
|                       |                   | lower(string)               | disconnect(connection)         | read(file)                   |
|                       |                   | upper(string)               | timeout(connection, seconds)   | move(old_path, new_path)     |
|                       |                   | split(string, delimeters)   | listen(server)                 | rename(old_name, new_name)   |
|                       |                   | join(string, delimeters)    | wait(connection)               | copy(old_path, new_path)     |
|                       |                   |                             |                                | exists(path)                 |
|                       |                   |                             |                                | pwd()                        |
|                       |                   |                             |                                | home()                       |
|                       |                   |                             |                                | chdir(location)              |
|                       |                   |                             |                                | listdir(location)            |
|                       |                   |                             |                                |                              |