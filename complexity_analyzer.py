
import ast
from radon.complexity import cc_visit
from radon.metrics import mi_visit
from radon.raw import analyze


def analyze_complexity(code):

    result = {
        "success": False,
        "error": None,
        "lines_of_code": 0,
        "logical_lines": 0,
        "blank_lines": 0,
        "comment_lines": 0,
        "function_count": 0,
        "class_count": 0,
        "average_complexity": 0,
        "maintainability_index": 0,
        "complexity_rating": "",
        "maintainability_rating": "",
        "blocks": [],
        "suggestions": []
    }

    if not code or not code.strip():
        result["error"] = "Please enter Python code."
        return result

    try:
        # Validate Python syntax
        tree = ast.parse(code)

        # Calculate raw code metrics
        raw_metrics = analyze(code)

        result["lines_of_code"] = raw_metrics.loc
        result["logical_lines"] = raw_metrics.lloc
        result["blank_lines"] = raw_metrics.blank
        result["comment_lines"] = raw_metrics.comments

        # Count functions and classes
        result["function_count"] = sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            for node in ast.walk(tree)
        )

        result["class_count"] = sum(
            isinstance(node, ast.ClassDef)
            for node in ast.walk(tree)
        )

        # Calculate cyclomatic complexity
        blocks = cc_visit(code)

        total_complexity = 0

        for block in blocks:

            complexity = block.complexity
            total_complexity += complexity

            if complexity <= 5:
                rating = "Low"
            elif complexity <= 10:
                rating = "Moderate"
            elif complexity <= 20:
                rating = "High"
            else:
                rating = "Very High"

            result["blocks"].append({
                "name": block.name,
                "type": block.letter,
                "complexity": complexity,
                "rating": rating
            })

        if blocks:
            result["average_complexity"] = round(
                total_complexity / len(blocks), 2
            )

        # Calculate maintainability index
        maintainability = mi_visit(code, multi=True)

        result["maintainability_index"] = round(
            maintainability, 2
        )

        if maintainability >= 20:
            result["maintainability_rating"] = "Good"
        elif maintainability >= 10:
            result["maintainability_rating"] = "Moderate"
        else:
            result["maintainability_rating"] = "Poor"

        # Overall complexity rating
        average = result["average_complexity"]

        if average <= 5:
            result["complexity_rating"] = "Low"
        elif average <= 10:
            result["complexity_rating"] = "Moderate"
        elif average <= 20:
            result["complexity_rating"] = "High"
        else:
            result["complexity_rating"] = "Very High"

        # Generate suggestions
        if result["average_complexity"] > 10:
            result["suggestions"].append(
                "Consider splitting complex functions into smaller functions."
            )

        if result["maintainability_index"] < 10:
            result["suggestions"].append(
                "Improve code structure and reduce complexity."
            )

        if result["function_count"] == 0:
            result["suggestions"].append(
                "Consider using functions to organize reusable code."
            )

        if result["comment_lines"] == 0 and result["lines_of_code"] > 10:
            result["suggestions"].append(
                "Add meaningful comments or docstrings where necessary."
            )

        if not result["suggestions"]:
            result["suggestions"].append(
                "Your code has reasonable complexity. "
                "Continue following clean coding practices."
            )

        result["success"] = True

    except SyntaxError as error:
        result["error"] = (
            f"Syntax error on line {error.lineno}: {error.msg}"
        )

    except Exception as error:
        result["error"] = f"Analysis failed: {str(error)}"

    return result
