
import ast
import subprocess
import sys


def test_python_code_has_valid_syntax():
    code = "x = 10\nprint(x)"
    ast.parse(code)


def test_ruff_command_is_available():
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "--version"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0


def test_ruff_detects_unused_import():
    code = "import os\nx = 10\n"
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--select", "F401"],
        input=code,
        capture_output=True,
        text=True
    )

    assert result.returncode == 1
