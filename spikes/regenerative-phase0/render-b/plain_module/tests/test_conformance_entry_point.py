"""Conformance tests for the taskman entry point."""

COMMANDS = ("add", "list", "done", "reopen", "remove", "show")


def test_no_arguments_prints_usage_to_stderr(run):
    # scenario: no-arguments-usage
    result = run()
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    for command in COMMANDS:
        assert command in result.stderr


def test_unknown_command_prints_usage_to_stderr(run):
    # scenario: unknown-command-usage
    result = run("frobnicate")
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    for command in COMMANDS:
        assert command in result.stderr
