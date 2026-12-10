# Dependencies

Modules to be rendered: taskman (taskman.plain). The spec has no `import` and no
`requires` frontmatter entries, so there are no dependency modules and no
dependency loops.

## Implementation dependencies

- :Implementation: is written in Python 3.12 using only the standard library, with no third-party dependencies.
- :TaskManagerApp: has its entry point in a file named taskman.py, invoked as "python3 taskman.py <command> [arguments]".
- :TaskStore: is created as an empty store on first use when tasks.json does not exist.
- :UnitTests: use the pytest framework and are run with the command "python3 -m pytest" from the code folder.

Present:
- Python 3.12 interpreter (`python3`) - present.
- Standard library only (`json`, `os`, `sys`, `datetime`, `argparse` not required) - present.
- pytest (test framework, available in the prepared virtualenv) - present.

## Test dependencies

- :ConformanceTests: use the pytest framework.
- :ConformanceTests: are run with the command "python3 -m pytest" against the tests folder.
- :ConformanceTests: must not access the network.
- :ConformanceTests: invoke :TaskManagerApp: through its command-line interface in a temporary working directory, so a real tasks.json is never touched.

Present:
- pytest - present.
- No network access required or performed - satisfied by design.
- A temporary working directory per test (pytest `tmp_path`) - satisfied by design.

## Change render (spec change: :Task: Tag)

The dependency lists above were re-gathered from the changed `taskman.plain` with
`plain_sections.py --include-filename impl-reqs|test-reqs taskman.plain` and are
unchanged: the new `:Task:` Tag attribute and the `add --tag TEXT` option add no
new implementation or test dependency. Everything required is present:

- Python 3.12 interpreter (`python3`) - present.
- Standard library only (`json`, `os`, `sys`, `re`, `datetime`) - present.
- pytest (test framework, available in the prepared virtualenv) - present.
