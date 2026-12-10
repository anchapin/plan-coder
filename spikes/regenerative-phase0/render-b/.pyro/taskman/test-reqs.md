- [x] :ConformanceTests: use the pytest framework.
  * `plain_module/tests/test_conformance_*.py` use pytest.
- [x] :ConformanceTests: are run with the command "python3 -m pytest" against the tests folder.
  * `cd plain_module/tests && python3 -m pytest` passes (30 tests); `python3 -m pytest plain_module/tests` from the project root passes as well.
- [x] :ConformanceTests: must not access the network.
  * The tests only spawn the local CLI with `subprocess` in a temporary directory; no network client is imported.
- [x] :ConformanceTests: invoke :TaskManagerApp: through its command-line interface in a temporary working directory, so a real tasks.json is never touched.
  * `plain_module/tests/conftest.py` runs `python3 <code>/taskman.py ...` with `cwd` set to a pytest `tmp_path`.
