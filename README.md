# AI-Powered Python Code Analysis and Automation Platform

CodePilot AI is a Flask-based web application that helps developers analyze, understand, debug, and test Python code using AI assistance and static analysis tools.

## Features

- **Code Analysis:** Detects syntax errors and code quality issues using Python AST and Ruff.
- **AI Code Explanation:** Explains Python code using Gemini AI with a local AST-based fallback.
- **Bug Detection:** Identifies common coding errors and potential bugs.
- **Code Correction:** Suggests corrections for Python code.
- **Test Case Generation:** Generates test cases for supported Python functions.
- **Automatic Test Execution:** Runs generated tests using Pytest.
- **Complexity Analysis:** Measures code complexity and maintainability using Radon.

## Security Note

The application executes submitted Python code to run tests. Code execution is not fully sandboxed. Use only trusted code and keep the application running locally. Do not expose it publicly for arbitrary code execution.

## Technologies Used

- Python
- Flask
- Google Gemini API
- Python AST
- Ruff
- Radon
- Pytest
- HTML, CSS and JavaScript

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/PachimatlaKeerthi/CodePilot-AI.git
cd CodePilot-AI
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment (Windows)

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Gemini API

Create a `.env` file in the project folder:

```env
GEMINI_API_KEY=your_api_key_here
```

Never upload your actual API key or `.env` file to GitHub.

### 6. Run the application

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Running Tests

Run automated tests using:

```bash
pytest -v
```

Note: Gemini API tests require a configured API key.

## Project Structure

```text
CodePilot-AI/
├── app.py
├── code_analyzer.py
├── gemini_assistant.py
├── complexity_analyzer.py
├── test_runner.py
├── test_complexity.py
├── test_gemini.py
├── test_ruff.py
├── requirements.txt
├── templates/
├── static/
├── .gitignore
├── homepage.png
└── README.md
```

## Limitations

- AI-generated suggestions may not always be correct.
- Static analysis cannot detect every possible runtime error.
- Test case generation supports a limited range of Python functions.
- Code execution is not fully sandboxed.

## Future Enhancements

- Secure isolated code execution.
- Support for additional programming languages.
- Improved debugging and reporting.
- Downloadable analysis reports.

## Author

Developed as an academic and portfolio project.

## Application Screenshot

![CodePilot AI Homepage](homepage.png)