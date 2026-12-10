"""Conformance tests for the "entry-point" functionality of the taskman module."""

COMMANDS = ("add", "list", "done", "reopen", "remove", "show")


def test_no_arguments_usage(run):
    """# no-arguments-usage"""
    result = run()
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    lowered = result.stderr.lower()
    assert "usage" in lowered
    for command in COMMANDS:
        assert command in result.stderr


def test_unknown_command_usage(run):
    """# unknown-command-usage"""
    result = run("frobnicate")
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    lowered = result.stderr.lower()
    assert "usage" in lowered
    for command in COMMANDS:
        assert command in result.stderr


def test_unknown_command_prints_the_same_usage_message(run):
    """The usage message of an unknown command equals the usage message of no arguments."""
    no_args = run()
    unknown = run("frobnicate")
    assert unknown.stderr == no_args.stderr
