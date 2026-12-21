
import os
import time
import ast
import re
import json
import operator

from dotenv import load_dotenv
from google import genai
from google.genai import types

# ==========================================
# 1. LOAD GEMINI API KEY
# ==========================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

# Do not stop the Flask application if the key is missing.
client = (
    genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30000)
    )
    if api_key else None
)


# ==========================================
# 2. COMMON GEMINI RESPONSE FUNCTION
# ==========================================

def generate_ai_response(prompt):

    if client is None:
        raise RuntimeError(
            "Gemini API key is missing. Local fallback will be used."
        )

    for attempt in range(3):

        try:
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")

            return response.text

        except Exception as error:

            error_message = str(error).lower()
            error_code = getattr(error, "code", None)

            if (
                "resource_exhausted" in error_message
                or "quota" in error_message
                or "free_tier_requests" in error_message
                or error_code == 429
            ):
                raise RuntimeError(
                    "Gemini free-tier quota request limit reached."
                ) from error

            if error_code in (500, 502, 503, 504):

                if attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue

            raise

def is_ai_unavailable_error(error):
    message = str(error).lower()
    error_code = getattr(error, "code", None)

    return (
        error_code in (429, 500, 502, 503, 504)
        or any(term in message for term in (
            "resource_exhausted",
            "quota",
            "free_tier_requests",
            "unavailable",
            "timeout",
            "api key is missing",
            "gemini api key",
            "service unavailable",
            "rate limit"
        ))
    )


# ==========================================
# 3. LOCAL PYTHON CODE EXPLANATION
# ==========================================

def generate_local_explanation(code):

    try:
        tree = ast.parse(code)

    except SyntaxError as error:
        return (
            "LOCAL PYTHON CODE EXPLANATION\n\n"
            "Syntax Error Found\n"
            f"Error: {error.msg}\n"
            f"Line: {error.lineno}\n\n"
            "Please correct the syntax and try again."
        )

    functions = []
    classes = []
    variables = set()
    loops = []
    conditions = []
    imports = []
    print_count = 0

    for node in ast.walk(tree):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)

        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)

        elif isinstance(node, (ast.For, ast.While)):
            loops.append(type(node).__name__)

        elif isinstance(node, ast.If):
            conditions.append("if condition")

        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(ast.unparse(node))

        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            variables.add(node.id)

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "print":
                print_count += 1

    result = [
        "LOCAL PYTHON CODE EXPLANATION",
        "",
        "1. Code Structure"
    ]

    if functions:
        result.append("Functions: " + ", ".join(functions))

    if classes:
        result.append("Classes: " + ", ".join(classes))

    if variables:
        result.append("Variables: " + ", ".join(sorted(variables)))

    if loops:
        result.append("Loops: " + ", ".join(loops))

    if conditions:
        result.append("Conditions: " + ", ".join(conditions))

    if imports:
        result.append("Imports: " + ", ".join(imports))

    result.extend([
        "",
        "2. Input and Output",
        "Check function parameters to identify inputs.",
        f"Print statements found: {print_count}",
        "",
        "3. Original Python Code",
        code,
        "",
        "4. Explanation",
        "This is a structural analysis using Python AST.",
        "It identifies functions, classes, variables, loops and conditions.",
        "It does not execute the code or fully understand its logic.",
        "",
        "Gemini was unavailable, so local analysis was used."
    ])

    return "\n".join(result)


# ==========================================
# 4. LOCAL PYTHON BUG DETECTION
# ==========================================


def generate_local_bug_report(code):

    try:
        tree = ast.parse(code)
        issues = []

        # 1. Check direct division by zero
        for node in ast.walk(tree):

            if isinstance(node, ast.BinOp):

                if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):

                    if (
                        isinstance(node.right, ast.Constant)
                        and node.right.value == 0
                        and not isinstance(node.right.value, bool)
                    ):
                        issues.append(
                            f"Division by zero at line {node.lineno}. "
                            "The program may raise ZeroDivisionError."
                        )

        # 2. Check mutable default arguments
        for node in ast.walk(tree):

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                defaults = node.args.defaults + node.args.kw_defaults

                for default in defaults:

                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        issues.append(
                            f"Mutable default argument in function "
                            f"'{node.name}' at line {node.lineno}. "
                            "Use None or create a new object inside the function."
                        )

        # 3. Check comparison with None using ==
        for node in ast.walk(tree):

            if isinstance(node, ast.Compare):

                if (
                    isinstance(node.left, ast.Constant)
                    and node.left.value is None
                    or any(
                        isinstance(item, ast.Constant)
                        and item.value is None
                        for item in node.comparators
                    )
                ):
                    if isinstance(node.ops[0], (ast.Eq, ast.NotEq)):
                        issues.append(
                            f"Use 'is None' or 'is not None' instead of "
                            f"equality comparison at line {node.lineno}."
                        )

        # 4. Check identity comparison with literal values
        for node in ast.walk(tree):

            if isinstance(node, ast.Compare):

                if isinstance(node.ops[0], (ast.Is, ast.IsNot)):

                    values = [node.left] + node.comparators

                    for value in values:

                        if (
                            isinstance(value, ast.Constant)
                            and value.value is not None
                        ):
                            issues.append(
                                f"Possible incorrect identity comparison "
                                f"at line {node.lineno}. "
                                "Use == or != for value comparison."
                            )
                            break

        # 5. Check bare except blocks
        for node in ast.walk(tree):

            if isinstance(node, ast.ExceptHandler):

                if node.type is None:
                    issues.append(
                        f"Bare except block at line {node.lineno}. "
                        "Catching all exceptions may hide unexpected errors."
                    )

        # 6. Check functions that contain return outside a function
        # (ast.parse normally rejects this, so syntax errors are handled below)

        # Remove duplicate messages
        issues = list(dict.fromkeys(issues))

        if issues:

            report = [
                "LOCAL PYTHON BUG DETECTION REPORT",
                "",
                "Status: Potential Issues Found",
                "",
                "The following suspicious patterns were detected:",
                ""
            ]

            for number, issue in enumerate(issues, start=1):
                report.append(f"{number}. Warning: {issue}")
                report.append("")

            report.extend([
                "Suggestion:",
                "Review each warning and verify whether it affects "
                "your program. Static analysis cannot confirm every bug.",
                "",
                "Detection Method: Local Python AST Analysis."
            ])

            return "\n".join(report)

        return (
            "LOCAL PYTHON BUG DETECTION REPORT\n\n"
            "Status: No Basic Issues Detected\n\n"
            "Your code passed the selected local static checks.\n\n"
            "Checks performed:\n"
            "- Syntax validation\n"
            "- Direct division by zero\n"
            "- Mutable default arguments\n"
            "- None comparison patterns\n"
            "- Suspicious identity comparisons\n"
            "- Bare except blocks\n\n"
            "Important: No warnings does not guarantee that your "
            "program is free from logical or runtime errors.\n\n"
            "Detection Method: Local Python AST Analysis."
        )

    except SyntaxError as error:

        return (
            "LOCAL PYTHON BUG DETECTION REPORT\n\n"
            "Status: Syntax Error Found\n\n"
            f"Error: {error.msg}\n"
            f"Line Number: {error.lineno}\n"
            f"Column Number: {error.offset}\n\n"
            "Suggestion: Correct the syntax near the reported line."
        )

# ==========================================
# 5. LOCAL PYTHON CODE CORRECTION
# ==========================================



def generate_local_fixed_code(code):
    """
    Safely attempts to fix simple Python syntax errors locally.
    Supports unmatched closing brackets and missing colons.
    """

    import ast
    import io
    import tokenize

    original_code = code
    corrected_code = code
    changes = []

    def validate(source):
        try:
            ast.parse(source)
            return True, None
        except SyntaxError as error:
            return False, error

    def remove_unmatched_closing_bracket(source, error):
        """
        Find an unmatched closing bracket using Python tokens.
        This avoids changing brackets inside strings and comments.
        """

        bracket_pairs = {
            ")": "(",
            "]": "[",
            "}": "{"
        }

        stack = []
        unmatched = []

        try:
            tokens = tokenize.generate_tokens(
                io.StringIO(source).readline
            )

            for token in tokens:
                if token.type != tokenize.OP:
                    continue

                value = token.string

                if value in ("(", "[", "{"):
                    stack.append((value, token.start))

                elif value in (")", "]", "}"):
                    if stack and stack[-1][0] == bracket_pairs[value]:
                        stack.pop()
                    elif not stack:
                        unmatched.append(token)

        except (tokenize.TokenError, IndentationError):
            return None

        # Prefer an unmatched closing bracket on the reported line.
        candidates = [
            token for token in unmatched
            if token.start[0] == error.lineno
        ]

        if len(candidates) != 1:
            return None

        token = candidates[0]
        lines = source.splitlines(keepends=True)

        line_index = token.start[0] - 1
        start = token.start[1]
        end = token.end[1]

        lines[line_index] = (
            lines[line_index][:start]
            + lines[line_index][end:]
        )

        return "".join(lines)

    def add_missing_colon(source, error):
        """Add a missing colon to a recognizable Python block header."""

        if not error.lineno:
            return None

        lines = source.splitlines(keepends=True)
        index = error.lineno - 1

        if index < 0 or index >= len(lines):
            return None

        line = lines[index]
        content = line.rstrip("\r\n")
        ending = line[len(content):]

        stripped = content.strip()

        if not stripped or stripped.startswith("#"):
            return None

        if stripped.endswith(":"):
            return None

        if "#" in stripped or ";" in stripped:
            return None

        block_keywords = (
            "if ", "elif ", "else", "for ", "while ",
            "def ", "class ", "try", "except",
            "finally", "with ", "async def ",
            "async for ", "async with ", "match ",
            "case "
        )

        if not stripped.startswith(block_keywords):
            return None

        lines[index] = content + ":" + ending
        return "".join(lines)

    # Check whether the original code already works.
    valid, error = validate(corrected_code)

    if valid:
        return (
            "LOCAL PYTHON CODE CORRECTION REPORT\n\n"
            "No syntax errors were found.\n\n"
            "Corrected Python Code:\n"
            f"{corrected_code}\n\n"
            "Changes Made:\n"
            "No changes were necessary.\n\n"
            "Note:\n"
            "The code passed Python AST syntax validation."
        )

    # Try a maximum of five safe corrections.
    for attempt in range(5):

        if error is None:
            break

        candidate = None
        description = None

        error_message = (error.msg or "").lower()

        if "unmatched" in error_message:
            candidate = remove_unmatched_closing_bracket(
                corrected_code, error
            )

            description = "Removed an unmatched closing bracket."

        elif "expected ':'" in error_message:
            candidate = add_missing_colon(
                corrected_code, error
            )

            description = "Added a missing colon to a block header."

        if candidate is None or candidate == corrected_code:
            break

        valid, new_error = validate(candidate)

        # Accept only a change that improves the syntax result.
        if valid:
            corrected_code = candidate
            changes.append(description)
            error = None
            break

        if (
            new_error is not None
            and new_error.lineno is not None
            and error.lineno is not None
            and new_error.lineno == error.lineno
            and new_error.msg == error.msg
        ):
            break

        corrected_code = candidate
        changes.append(description)
        error = new_error

    # Final syntax validation.
    valid, final_error = validate(corrected_code)

    if valid:
        changes_text = "\n".join(
            f"{number}. {change}"
            for number, change in enumerate(changes, start=1)
        )

        if not changes_text:
            changes_text = "No automatic changes were necessary."

        return (
            "Corrected Python Code:\n"
            f"{corrected_code}\n\n"
            "Changes Made:\n"
            f"{changes_text}\n\n"
            "Note:\n"
            "The corrected code passed Python syntax validation. "
            "Please run and review it before using it."
        )

    error_message = (
        final_error.msg if final_error else "Unknown syntax error"
    )

    error_line = (
        final_error.lineno if final_error else "Unknown"
    )

    changes_text = (
        "\n".join(changes)
        if changes
        else "No safe automatic correction could be applied."
    )

    return (
        "LOCAL PYTHON CODE CORRECTION REPORT\n\n"
        "Automatic correction was unsuccessful.\n\n"
        f"Error: {error_message}\n"
        f"Line: {error_line}\n\n"
        "Changes Attempted:\n"
        f"{changes_text}\n\n"
        "Note:\n"
        "The local correction system could not safely repair "
        "the remaining syntax error. Please review the code manually."
    )

# ==========================================
# 6. AI CODE EXPLANATION
# ==========================================

def explain_code(code):

    prompt = f"""
You are an expert Python programming assistant.

Explain the following Python code in simple English.

Include:
1. What the code does.
2. Explanation of important lines.
3. Input and output.
4. A simple example if necessary.

Use beginner-friendly language.

Python Code:
{code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):
            return generate_local_explanation(code)

        raise


# ==========================================
# 7. AI BUG DETECTION
# ==========================================

def detect_bugs(code):

    prompt = f"""
You are a Python debugging assistant.

Analyze the following Python code.

Identify:
1. Syntax errors.
2. Logical errors.
3. Runtime errors.
4. Possible bugs.
5. Why each problem occurs.
6. Suggestions to correct the problems.

If no bugs are found, clearly mention that.

Python Code:
{code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):
            return generate_local_bug_report(code)

        raise


# ==========================================
# 8. AI CODE CORRECTION
# ==========================================

def generate_fixed_code(code):

    prompt = f"""
You are an expert Python developer and debugging assistant.

Analyze the following Python code and correct any errors you can identify.

IMPORTANT: Your response MUST follow this exact format.

Corrected Python Code:
Write only the complete corrected Python code here.
Do not use Markdown code fences.

Changes Made:
Explain each correction in simple English.
If no changes are required, write "No corrections were needed."

Note:
Mention any remaining limitations or errors that could not be fixed.

Rules:
1. Always include all three headings exactly as written.
2. Do not change the heading names.
3. Return valid Python code under Corrected Python Code.
4. Preserve the original program's intended functionality.
5. Do not invent errors.
6. If the original code is already correct, return it unchanged.
7. Do not claim that the code has been executed or tested.

Python Code:
{code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):
            return generate_local_fixed_code(code)

        raise


# ==========================================
# 9. SAFE EXPRESSION EVALUATOR
# ==========================================

def evaluate_safe_expression(node, values):

    binary_operations = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow
    }

    unary_operations = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_
    }

    if isinstance(node, ast.Constant):

        if isinstance(node.value, (int, float, bool, str, type(None))):
            return node.value

    elif isinstance(node, ast.Name):

        if node.id in values:
            return values[node.id]

    elif isinstance(node, ast.BinOp):

        operation = binary_operations.get(type(node.op))

        if operation:
            left = evaluate_safe_expression(node.left, values)
            right = evaluate_safe_expression(node.right, values)
            return operation(left, right)

    elif isinstance(node, ast.UnaryOp):

        operation = unary_operations.get(type(node.op))

        if operation:
            value = evaluate_safe_expression(node.operand, values)
            return operation(value)

    elif isinstance(node, ast.Call):

        allowed_functions = {
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum,
            "len": len,
            "sorted": sorted
        }

        if (
            isinstance(node.func, ast.Name)
            and node.func.id in allowed_functions
            and not node.keywords
        ):
            arguments = [
                evaluate_safe_expression(arg, values)
                for arg in node.args
            ]

            return allowed_functions[node.func.id](*arguments)

    elif isinstance(node, (ast.List, ast.Tuple)):

        items = [
            evaluate_safe_expression(item, values)
            for item in node.elts
        ]

        return items if isinstance(node, ast.List) else tuple(items)

    raise ValueError("Unsupported Python expression.")


# ==========================================
# 10. LOCAL TEST CASE REPORT GENERATOR
# ==========================================

def generate_local_test_case_report(code):

    try:
        tree = ast.parse(code)

    except SyntaxError as error:
        return (
            "LOCAL TEST CASE GENERATION REPORT\n\n"
            "Cannot generate test cases because the code has a syntax error.\n\n"
            f"Error: {error.msg}\n"
            f"Line: {error.lineno}\n\n"
            "Correct the syntax and try again."
        )

    sample_inputs = {
        0: [[], []],
        1: [[2], [0], [-2], [10]],
        2: [[2, 3], [0, 5], [-2, 4], [3, 3]],
        3: [[1, 2, 3], [0, 0, 0], [-1, 2, 3]]
    }

    report = [
        "LOCAL PYTHON TEST CASE GENERATION REPORT",
        "",
        "Gemini is unavailable. Test cases were generated locally.",
        ""
    ]

    functions_found = 0
    cases_generated = 0

    for function in tree.body:

        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        functions_found += 1

        arguments = function.args.args

        report.extend([
            f"Function: {function.name}",
            f"Number of parameters: {len(arguments)}"
        ])

        if len(arguments) > 3:
            report.append(
                "Local test generation does not support more than "
                "three parameters."
            )
            report.append("")
            continue

        parameter_names = [arg.arg for arg in arguments]

        return_expression = None

        if (
            len(function.body) == 1
            and isinstance(function.body[0], ast.Return)
        ):
            return_expression = function.body[0].value

        inputs_list = sample_inputs[len(arguments)]

        if len(arguments) == 0:
            inputs_list = [[], []]

        for case_number, inputs in enumerate(inputs_list, start=1):

            input_values = dict(zip(parameter_names, inputs))
            expected_text = "Cannot be calculated by local analysis."

            if return_expression is not None:

                try:
                    expected = evaluate_safe_expression(
                        return_expression,
                        input_values
                    )
                    expected_text = repr(expected)

                except Exception:
                    pass

            input_text = ", ".join(
                f"{name}={value!r}"
                for name, value in zip(parameter_names, inputs)
            )

            if not input_text:
                input_text = "No arguments"

            category = (
                "Normal case" if case_number == 1
                else "Edge case" if case_number == 2
                else "Boundary / additional case"
            )

            report.extend([
                f"Test Case {case_number}: {category}",
                f"Input: {function.name}({input_text})",
                f"Expected Output: {expected_text}",
                ""
            ])

            cases_generated += 1

        report.append(
            "Note: These are suggested inputs. Expected outputs are "
            "calculated only for supported simple return expressions."
        )
        report.append("")

    if functions_found == 0:

        return (
            "LOCAL PYTHON TEST CASE GENERATION REPORT\n\n"
            "No top-level Python functions were found.\n\n"
            "Local test generation currently creates test cases "
            "for functions. Gemini may be able to analyze other code."
        )

    report.extend([
        "SUMMARY",
        f"Functions found: {functions_found}",
        f"Test cases generated: {cases_generated}",
        "",
        "Limitation: Local analysis does not execute your original "
        "program. For complex functions, expected outputs must be "
        "verified by running the program."
    ])

    return "\n".join(report)


# ==========================================
# 11. LOCAL EXECUTABLE TEST GENERATOR
# ==========================================

def generate_local_executable_tests(code):

    try:
        tree = ast.parse(code)

    except SyntaxError:
        return (
            "import pytest\n\n"
            "def test_local_fallback_unavailable():\n"
            "    pytest.skip("
            "'Correct the Python syntax before generating local tests.'"
            ")\n"
        )

    test_functions = []

    sample_inputs = {
        1: [[2], [3], [0], [-2]],
        2: [[2, 3], [0, 5], [-2, 4], [3, 3]],
        3: [[1, 2, 3], [0, 0, 0], [-1, 2, 3]]
    }

    for function in tree.body:

        if not isinstance(function, ast.FunctionDef):
            continue

        arguments = function.args.args

        if (
            not arguments
            or len(arguments) > 3
            or function.args.defaults
            or function.args.vararg
            or function.args.kwarg
            or function.args.kwonlyargs
            or len(function.body) != 1
            or not isinstance(function.body[0], ast.Return)
            or function.body[0].value is None
        ):
            continue

        parameter_names = [arg.arg for arg in arguments]
        return_expression = function.body[0].value

        for case_number, inputs in enumerate(
            sample_inputs[len(arguments)], start=1
        ):

            values = dict(zip(parameter_names, inputs))

            try:
                expected = evaluate_safe_expression(
                    return_expression,
                    values
                )

                expected_code = repr(expected)

            except Exception:
                continue

            actual_arguments = ", ".join(
                repr(value) for value in inputs
            )

            test_name = f"test_{function.name}_case_{case_number}"

            test_functions.append(
                f'''
def {test_name}():
    expected = {expected_code}
    actual = {function.name}({actual_arguments})

    report = {{
        "test_name": "{function.name} test case {case_number}",
        "expected": str(expected),
        "actual": str(actual),
        "status": "Passed" if expected == actual else "Failed"
    }}

    print("TEST_RESULT:" + json.dumps(report))
    assert actual == expected
'''
            )

    if not test_functions:
        return (
            "import pytest\n\n"
            "def test_local_fallback_unavailable():\n"
            "    pytest.skip("
            "'Local test generation supports simple functions "
            "with one return expression and up to three parameters.'"
            ")\n"
        )

    return (
        "import json\n"
        "import pytest\n\n"
        + "\n".join(test_functions)
    )


# ==========================================
# 12. AI TEST CASE GENERATION
# ==========================================

def generate_test_cases(code):

    prompt = f"""
You are an expert Python software testing engineer.

Analyze the following Python code and generate useful test cases.

Include:
1. Normal test cases.
2. Edge test cases.
3. Boundary test cases.
4. Expected outputs.
5. A short explanation for each test case.

Present the result in a clear and organized format.

Python Code:
{code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):
            return generate_local_test_case_report(code)

        raise


# ==========================================
# 13. AUTOMATIC EXECUTABLE TEST GENERATION
# ==========================================

def generate_executable_tests(code):

    prompt = f"""
You are an expert Python testing engineer.

Generate pytest test functions for the given Python code.

Rules:
1. Return only executable Python code.
2. Do not use Markdown code fences.
3. Do not repeat the original function.
4. Include normal, edge, and boundary test cases.
5. Include import pytest and import json.
6. For every test case:
   - Store expected output in a variable.
   - Store actual output in a variable.
   - Print a JSON report using this exact format:

     print("TEST_RESULT:" + json.dumps({{
         "test_name": "descriptive test name",
         "expected": str(expected),
         "actual": str(actual),
         "status": "Passed" if expected == actual else "Failed"
     }}))

   - Use assert actual == expected.

7. For tests expecting exceptions, report the expected exception
   and whether it occurred.
8. Do not include explanations.
9. Generate tests for the actual functions in the given code.

Python Code:
{code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):
            return generate_local_executable_tests(code)

        raise


# ==========================================
# 14. BEGINNER-FRIENDLY TEST EXPLANATION
# ==========================================

def explain_test_cases(code, test_code):

    prompt = f"""
You are a Python teacher.

Explain the following pytest test code to a beginner.

For every test function, explain:

1. What is being tested?
2. What input is used?
3. What output is expected?
4. Why is this test important?

Use very simple English.
Avoid complicated technical words.

Original Python Code:
{code}

Generated Test Code:
{test_code}
"""

    try:
        return generate_ai_response(prompt)

    except Exception as error:

        if is_ai_unavailable_error(error):

            try:
                tree = ast.parse(test_code)
                test_names = [
                    node.name
                    for node in tree.body
                    if isinstance(node, ast.FunctionDef)
                    and node.name.startswith("test_")
                ]

                if test_names:
                    explanations = [
                        "LOCAL TEST EXPLANATION",
                        "",
                        "Gemini was unavailable. Here is a basic explanation.",
                        ""
                    ]

                    for name in test_names:
                        explanations.append(
                            f"{name}: This test checks whether the "
                            "function returns the expected result."
                        )

                    return "\n".join(explanations)

            except SyntaxError:
                pass

            return (
                "LOCAL TEST EXPLANATION\n\n"
                "Gemini was unavailable. The generated test code "
                "could not be analyzed. Please review the test "
                "functions and their expected values."
            )

        raise
