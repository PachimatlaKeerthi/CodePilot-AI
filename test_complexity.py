
from complexity_analyzer import analyze_complexity

code = """def calculate_total(a, b):
    if a > 0:
        if b > 0:
            return a + b
    return 0
"""

result = analyze_complexity(code)

print("\n===== CODE COMPLEXITY RESULTS =====")
print("Success:", result["success"])
print("Error:", result["error"])
print("Function Count:", result["function_count"])
print("Class Count:", result["class_count"])
print("Average Complexity:", result["average_complexity"])
print("Maintainability Index:", result["maintainability_index"])
print("Complexity Rating:", result["complexity_rating"])
print("Function Details:", result["blocks"])
print("Suggestions:", result["suggestions"])
