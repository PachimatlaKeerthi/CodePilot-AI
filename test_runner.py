
import os
import re
import json
import subprocess
import tempfile
import sys


def run_tests(code, test_code):

    with tempfile.TemporaryDirectory() as temp_dir:

        source_file = os.path.join(temp_dir, "user_code.py")
        test_file = os.path.join(temp_dir, "test_user_code.py")

        # Save user's Python code
        with open(source_file, "w", encoding="utf-8") as file:
            file.write(code)

        # Save generated test code
        with open(test_file, "w", encoding="utf-8") as file:
            file.write("from user_code import *\n\n")
            file.write(test_code)

        try:

            # Pytest command
            command = [
                sys.executable,
                "-m",
                "pytest",
                "-v",
                "-rP",
                "--tb=short",
                test_file
            ]

            # Execute pytest
            result = subprocess.run(
                command,
                cwd=temp_dir,
                capture_output=True,
                text=True,
                timeout=10,
                check=False
            )

            # Combine output
            output = result.stdout + result.stderr

            # Normalize line endings
            output = output.replace("\r\n", "\n")
            output = output.replace("\r", "\n")

            # Extract individual test results
            test_results = []

            for line in output.splitlines():

                if "TEST_RESULT:" in line:

                    try:
                        json_text = line.split(
                            "TEST_RESULT:", 1
                        )[1].strip()

                        report = json.loads(json_text)
                        test_results.append(report)

                    except (json.JSONDecodeError, ValueError):
                        continue

            # Count test results from pytest summary
            passed = re.search(r"(\d+) passed", output)
            failed = re.search(r"(\d+) failed", output)
            errors = re.search(r"(\d+) error", output)
            skipped = re.search(r"(\d+) skipped", output)

            passed_count = int(passed.group(1)) if passed else 0
            failed_count = int(failed.group(1)) if failed else 0
            error_count = int(errors.group(1)) if errors else 0
            skipped_count = int(skipped.group(1)) if skipped else 0

            total = (
                passed_count
                + failed_count
                + error_count
                + skipped_count
            )

            percentage = (
                (passed_count / total) * 100
                if total > 0 else 0
            )

            # Extract pytest final summary
            summary_match = re.search(
                r"(\d+ passed(?:,\s*\d+ failed)?"
                r"(?:,\s*\d+ error)?"
                r"(?:,\s*\d+ skipped)?"
                r"\s+in\s+[\d.]+s)",
                output
            )

            summary = (
                summary_match.group(1)
                if summary_match
                else "Test execution completed."
            )

            # Build clean detailed report
            clean_lines = [
                "PYTHON TEST EXECUTION REPORT",
                ""
            ]

            for test in test_results:

                name = test.get("test_name", "Test")
                status = test.get("status", "Unknown").upper()

                clean_lines.append(
                    f"{name} : {status}"
                )

            clean_lines.extend([
                "",
                "",
                summary
            ])

            clean_output = "\n".join(clean_lines)

            return {
                "success": result.returncode == 0,
                "output": clean_output,
                "total": total,
                "passed": passed_count,
                "failed": failed_count,
                "errors": error_count,
                "skipped": skipped_count,
                "percentage": round(percentage, 2),
                "test_results": test_results
            }

        except subprocess.TimeoutExpired:

            return {
                "success": False,
                "output": "Test execution timed out. Please check your Python code.",
                "total": 0,
                "passed": 0,
                "failed": 0,
                "errors": 0,
                "skipped": 0,
                "percentage": 0,
                "test_results": []
            }

        except Exception as error:

            return {
                "success": False,
                "output": f"Test execution error: {str(error)}",
                "total": 0,
                "passed": 0,
                "failed": 0,
                "errors": 0,
                "skipped": 0,
                "percentage": 0,
                "test_results": []
            }


def compare_outputs(expected, actual):

    return {
        "expected": str(expected),
        "actual": str(actual),
        "status": (
            "Passed"
            if expected == actual
            else "Failed"
        )
    }
