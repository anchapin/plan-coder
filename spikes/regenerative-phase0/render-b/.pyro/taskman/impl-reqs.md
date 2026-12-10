- [x] :Implementation: is written in Python 3.12 using only the standard library, with no third-party dependencies.
  * `plain_module/code/taskman.py` imports only `json`, `os`, `re`, `sys`, `datetime`; it runs under plain `python3`.
- [x] :TaskManagerApp: has its entry point in a file named taskman.py, invoked as "python3 taskman.py <command> [arguments]".
  * `plain_module/code/taskman.py` is the entry point (`python3 taskman.py <command> [arguments]`); the copy in `dist/taskman.py` keeps the same name.
- [x] :TaskStore: is created as an empty store on first use when tasks.json does not exist.
  * `TaskStore._load()` writes an empty store to `tasks.json` in the current working directory when the file is missing.
- [x] :UnitTests: use the pytest framework and are run with the command "python3 -m pytest" from the code folder.
  * `plain_module/code/test_taskman_unit.py` uses pytest; `cd plain_module/code && python3 -m pytest` passes (21 tests).
