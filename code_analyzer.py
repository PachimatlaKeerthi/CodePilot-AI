
import ast
import json
import os
import shutil
import subprocess
import tempfile


def analyze_code(code):

    # Step 1: Validate input
    if not isinstance(code, str) or not code.strip():
        return {
            "status": "error",
            "message": "Please enter Python code before starting analysis.",
            "line": None,
            "quality_issues": []
        }

    # Step 2: Check Python syntax
    try:
        ast.parse(code)

    except SyntaxError as error:
        return {
            "status": "error",
            "message": f"Syntax Error: {error.msg}",
            "line": error.lineno,
            "column": error.offset,
            "quality_issues": []
        }

    # Step 3: Check code quality using Ruff
    quality_issues = []
    file_path = None

    try:
        ruff_path = shutil.which("ruff")

        if not ruff_path:
            raise FileNotFoundError("Ruff is not installed.")

        # Create a temporary Python file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            encoding="utf-8",
            delete=False
        ) as temp_file:

            temp_file.write(code)
            file_path = temp_file.name

        # Execute Ruff
        result = subprocess.run(
            [
                ruff_path,
                "check",
                "--select",
                "E,F",
                "--output-format",
                "json",
                file_path
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        # Ruff returns 0 when no issues are found
        # Ruff returns 1 when code quality issues are found
        if result.returncode in (0, 1):

            try:
                issues = json.loads(result.stdout or "[]")

            except json.JSONDecodeError:
                raise RuntimeError("Unable to read Ruff analysis results.")

            for issue in issues:

                code_type = issue.get("code", "")
                message = issue.get("message", "")
                location = issue.get("location", {})

                # Beginner-friendly explanations
                if code_type == "F401":
                    title = "Unused Import"
                    suggestion = (
                        "This import is not used in your program. "
                        "Remove it if you do not need it."
                    )

                elif code_type == "F841":
                    title = "Unused Variable"
                    suggestion = (
                        "This variable is assigned a value but never used. "
                        "Use it or remove the unnecessary assignment."
                    )

                elif code_type == "E501":
                    title = "Line Too Long"
                    suggestion = (
                        "The line is too long. Break it into smaller lines "
                        "to improve readability."
                    )

                elif code_type == "E722":
                    title = "Bare Except Statement"
                    suggestion = (
                        "Avoid using a bare except statement. "
                        "Catch a specific exception instead."
                    )

                elif code_type == "F811":
                    title = "Redefined Name"
                    suggestion = (
                        "A name is defined more than once. "
                        "Check for duplicate function or variable definitions."
                    )

                else:
                    title = "Code Quality Issue"
                    suggestion = (
                        f"Review this issue and correct it: {message}"
                    )

                quality_issues.append({
                    "code": code_type,
                    "title": title,
                    "message": message,
                    "suggestion": suggestion,
                    "line": location.get("row"),
                    "column": location.get("column")
                })

        else:
            error_message = (
                result.stderr.strip()
                or result.stdout.strip()
                or "Ruff could not complete the analysis."
            )

            quality_issues.append({
                "code": "RUFF",
                "title": "Ruff Analysis Failed",
                "message": error_message,
                "suggestion": (
                    "Check your Ruff installation and try again."
                )
            })

    except subprocess.TimeoutExpired:
        quality_issues.append({
            "code": "TIMEOUT",
            "title": "Analysis Timed Out",
            "message": "Ruff analysis took too long.",
            "suggestion": "Try analyzing a smaller code sample."
        })

    except FileNotFoundError:
        quality_issues.append({
            "code": "RUFF",
            "title": "Ruff Not Found",
            "message": "Ruff is not installed or could not be located.",
            "suggestion": (
                "Activate your virtual environment and run: "
                "python -m pip install ruff"
            )
        })

    except Exception as error:
        quality_issues.append({
            "code": "RUFF",
            "title": "Analysis Error",
            "message": str(error),
            "suggestion": "Check the error and try running the analysis again."
        })

    finally:
        # Always remove the temporary file
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    # Step 4: Return analysis results
    if quality_issues:
        message = "Syntax check completed. Code quality issues were found."
    else:
        message = "Syntax and code quality checks completed successfully!"

    return {
        "status": "success",
        "message": message,
        "quality_issues": quality_issues
    }
