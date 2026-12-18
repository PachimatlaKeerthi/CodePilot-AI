
import ast
import markdown
import bleach

from flask import Flask, render_template, request

from code_analyzer import analyze_code
from complexity_analyzer import analyze_complexity

from gemini_assistant import (
    explain_code,
    detect_bugs,
    generate_fixed_code,
    generate_test_cases,
    generate_executable_tests,
    explain_test_cases
)

from test_runner import run_tests


app = Flask(__name__)


# ==========================================
# COMMON AI ERROR HANDLING
# ==========================================

def get_ai_error_message(error):

    print("\n========== AI SERVICE ERROR ==========")
    print(repr(error))
    print("======================================\n")

    error_text = str(error).lower()

    if (
        "resource_exhausted" in error_text
        or "quota" in error_text
        or "free_tier_requests" in error_text
        or "429" in error_text
    ):
        return (
            "Gemini free-tier request limit reached. "
            "Please try again after the quota resets."
        )

    return (
        "AI service is temporarily unavailable. "
        "Please check the terminal for error details and try again."
    )


# ==========================================
# COMMON CODE INPUT
# ==========================================

def get_submitted_code():

    return request.form.get("code", "")


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("home.html")


# ==========================================
# LOCAL TEST EXPLANATIONS
# ==========================================

def build_local_test_explanations(test_code, result):

    explanations = []

    try:

        tree = ast.parse(test_code)
        actual_calls = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Assign):

                is_actual = any(
                    isinstance(target, ast.Name)
                    and target.id == "actual"
                    for target in node.targets
                )

                if is_actual and isinstance(node.value, ast.Call):
                    actual_calls.append(node.value)

        test_results = result.get("test_results", [])

        for index, test in enumerate(test_results):

            if index < len(actual_calls):

                call = actual_calls[index]

                function_name = ast.unparse(call.func)

                input_values = [
                    ast.unparse(argument)
                    for argument in call.args
                ]

                function_call = (
                    f"{function_name}({', '.join(input_values)})"
                )

                input_description = ", ".join(input_values)

            else:

                function_call = "Not available"
                input_description = "Not available"

            if test.get("status") == "Passed":

                meaning = (
                    "The function returned the expected result "
                    "for these input values. This test passed."
                )

            else:

                meaning = (
                    "The function returned a different result "
                    "from the expected result. Check your code "
                    "for a possible problem."
                )

            explanations.append({

                "test_name": test.get(
                    "test_name",
                    f"Test {index + 1}"
                ),

                "function_call": function_call,
                "input_values": input_description,
                "expected": test.get("expected", ""),
                "actual": test.get("actual", ""),
                "status": test.get("status", ""),
                "meaning": meaning

            })

    except Exception as error:

        print("\nLOCAL TEST EXPLANATION ERROR:", repr(error))

    return explanations


# ==========================================
# CODE ANALYSIS
# ==========================================

@app.route("/analyze", methods=["GET", "POST"])
def analyze():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "analyze.html",
                code="",
                error_message="Please enter Python code."
            )

        try:

            result = analyze_code(code)

            return render_template(
                "result.html",
                result=result,
                code=code
            )

        except Exception as error:

            print("\nCODE ANALYSIS ERROR:", repr(error))

            return render_template(
                "analyze.html",
                code=code,
                error_message="Code analysis failed. Please try again."
            )

    return render_template(
        "analyze.html",
        code="",
        error_message=None
    )


# ==========================================
# AI CODE EXPLANATION
# ==========================================

@app.route("/explain", methods=["GET", "POST"])
def explain():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "explain.html",
                code="",
                explanation=None,
                error_message="Please enter Python code first."
            )

        try:

            explanation = explain_code(code)

            return render_template(
                "explain.html",
                code=code,
                explanation=explanation,
                error_message=None
            )

        except Exception as error:

            error_message = get_ai_error_message(error)

            return render_template(
                "explain.html",
                code=code,
                explanation=None,
                error_message=error_message
            )

    return render_template(
        "explain.html",
        code="",
        explanation=None,
        error_message=None
    )


# ==========================================
# AI BUG DETECTION
# ==========================================

@app.route("/bugs", methods=["GET", "POST"])
def bugs():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "bugs.html",
                code="",
                bug_report=None,
                error_message="Please enter Python code first."
            )

        try:

            bug_report = detect_bugs(code)

            return render_template(
                "bugs.html",
                code=code,
                bug_report=bug_report,
                error_message=None
            )

        except Exception as error:

            error_message = get_ai_error_message(error)

            return render_template(
                "bugs.html",
                code=code,
                bug_report=None,
                error_message=error_message
            )

    return render_template(
        "bugs.html",
        code="",
        bug_report=None,
        error_message=None
    )


# ==========================================
# AI CODE CORRECTION
# ==========================================

@app.route("/fix", methods=["GET", "POST"])
def fix():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "fix.html",
                code="",
                fixed_code=None,
                error_message="Please enter Python code first."
            )

        try:

            fixed_code = generate_fixed_code(code)

            return render_template(
                "fix.html",
                code=code,
                fixed_code=fixed_code,
                error_message=None
            )

        except Exception as error:

            error_message = get_ai_error_message(error)

            return render_template(
                "fix.html",
                code=code,
                fixed_code=None,
                error_message=error_message
            )

    return render_template(
        "fix.html",
        code="",
        fixed_code=None,
        error_message=None
    )


# ==========================================
# AI TEST CASE GENERATION
# ==========================================

@app.route("/test-cases", methods=["GET", "POST"])
def test_cases():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "test_cases.html",
                code="",
                test_report=None,
                formatted_report=None,
                error_message="Please enter Python code first."
            )

        try:

            test_report = generate_test_cases(code)

            formatted_report = bleach.clean(
                markdown.markdown(
                    test_report,
                    extensions=[
                        "tables",
                        "fenced_code",
                        "nl2br"
                    ]
                ),
                tags=[
                    "h1", "h2", "h3", "h4",
                    "p", "strong", "em",
                    "ul", "ol", "li",
                    "table", "thead", "tbody",
                    "tr", "th", "td",
                    "pre", "code",
                    "blockquote", "br", "hr"
                ],
                attributes={
                    "code": ["class"]
                },
                strip=True
            )

            return render_template(
                "test_cases.html",
                code=code,
                test_report=test_report,
                formatted_report=formatted_report,
                error_message=None
            )

        except Exception as error:

            error_message = get_ai_error_message(error)

            return render_template(
                "test_cases.html",
                code=code,
                test_report=None,
                formatted_report=None,
                error_message=error_message
            )

    return render_template(
        "test_cases.html",
        code="",
        test_report=None,
        formatted_report=None,
        error_message=None
    )


# ==========================================
# AUTOMATIC TEST EXECUTION
# ==========================================

@app.route("/execute-tests", methods=["GET", "POST"])
def execute_tests():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "execute_tests.html",
                code="",
                test_code=None,
                result=None,
                test_explanation=None,
                test_explanations=[],
                error_message="Please enter Python code first."
            )

        try:

            test_code = generate_executable_tests(code)

            result = run_tests(code, test_code)

            raw_output = result.get("output") or ""

            result["output"] = (
                raw_output
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )

            test_explanations = build_local_test_explanations(
                test_code,
                result
            )

            try:

                test_explanation = explain_test_cases(
                    code,
                    test_code
                )

            except Exception as error:

                print(
                    "\nTEST EXPLANATION ERROR:",
                    repr(error)
                )

                test_explanation = None

            return render_template(
                "execute_tests.html",
                code=code,
                test_code=test_code,
                result=result,
                test_explanation=test_explanation,
                test_explanations=test_explanations,
                error_message=None
            )

        except Exception as error:

            print("\nTEST EXECUTION ERROR:", repr(error))

            error_message = get_ai_error_message(error)

            return render_template(
                "execute_tests.html",
                code=code,
                test_code=None,
                result=None,
                test_explanation=None,
                test_explanations=[],
                error_message=error_message
            )

    return render_template(
        "execute_tests.html",
        code="",
        test_code=None,
        result=None,
        test_explanation=None,
        test_explanations=[],
        error_message=None
    )


# ==========================================
# CODE COMPLEXITY ANALYZER
# ==========================================

@app.route("/complexity", methods=["GET", "POST"])
def complexity():

    if request.method == "POST":

        code = get_submitted_code()

        if not code.strip():

            return render_template(
                "complexity.html",
                code="",
                result=None,
                error_message="Please enter Python code first."
            )

        try:

            result = analyze_complexity(code)

            return render_template(
                "complexity.html",
                code=code,
                result=result,
                error_message=None
            )

        except Exception as error:

            print("\nCOMPLEXITY ANALYSIS ERROR:", repr(error))

            return render_template(
                "complexity.html",
                code=code,
                result=None,
                error_message="Complexity analysis failed. Please try again."
            )

    return render_template(
        "complexity.html",
        code="",
        result=None,
        error_message=None
    )


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)
