
from complexity_analyzer import analyze_complexity


def test_complexity_analysis_success():
    code = """
def calculate_total(a, b):
    if a > 0:
        if b > 0:
            return a + b
    return 0
"""
    result = analyze_complexity(code)

    assert result["success"] is True


def test_function_count():
    code = """
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b
"""
    result = analyze_complexity(code)

    assert result["function_count"] == 2


def test_class_count():
    code = """
class Calculator:
    pass
"""
    result = analyze_complexity(code)

    assert result["class_count"] == 1
