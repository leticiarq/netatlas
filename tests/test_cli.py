"""Tests for the initial command-line interface."""

import pytest

from netatlas import __version__
from netatlas.cli import main


def test_help_is_shown_without_a_command(capsys) -> None:
    assert main([]) == 0

    output = capsys.readouterr().out
    assert "usage: netatlas" in output
    assert "--help" in output


def test_version_is_shown(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        main(["--version"])

    assert error.value.code == 0

    assert capsys.readouterr().out.strip() == f"netatlas {__version__}"
