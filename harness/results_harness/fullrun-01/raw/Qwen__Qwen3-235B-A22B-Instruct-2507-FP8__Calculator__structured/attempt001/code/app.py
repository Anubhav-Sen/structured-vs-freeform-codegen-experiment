from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn
import re

app = FastAPI(
    title="MyCalculator",
    description="MyCalculator is a simple webapp that lets users do easy math",
    version="1.0.11"
)

templates = Jinja2Templates(directory="templates")

class CalculationRequest(BaseModel):
    expression: str

def validate_expression(expr: str) -> bool:
    # Remove whitespace
    expr = expr.replace(" ", "")
    # Check if the expression contains only allowed characters
    if not re.fullmatch(r"^[0-9+\-*/().]+$", expr):
        return False
    # Check for balanced parentheses
    if expr.count("(") != expr.count(")"):
        return False
    # Check for empty parentheses
    if "()" in expr:
        return False
    # Check if expression ends with an operator
    if expr and expr[-1] in "+-*/":
        return False
    # Check for consecutive operators (except for parentheses)
    if re.search(r"[+\-*/]{2,}", re.sub(r"\([^)]*\)", "", expr)):
        return False
    return True

def calculate_expression(expr: str) -> str:
    # Remove whitespace
    expr = expr.replace(" ", "")
    
    # Validate expression
    if not validate_expression(expr):
        raise ValueError("Invalid expression")
    
    # Simple calculation using eval (safe due to validation)
    try:
        # Using eval with a restricted namespace for safety
        result = eval(expr, {"__builtins__": {}}, {})
        # Format result to avoid scientific notation and handle floats
        if isinstance(result, float):
            if result.is_integer():
                return str(int(result))
            else:
                return str(round(result, 10))  # Round to avoid floating point issues
        return str(result)
    except Exception as e:
        raise ValueError("Calculation error")

@app.post("/calculator")
async def calculate(request: CalculationRequest):
    try:
        result = calculate_expression(request.expression)
        return {"result": result}
    except ValueError:
        return {"detail": "Invalid input"}, 400

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

if __name__ == "__main__":
    # Create templates directory and index.html if they don't exist
    import os
    if not os.path.exists("templates"):
        os.makedirs("templates")
    
    # Create a simple HTML template
    template_content = """
<!DOCTYPE html>
<html>
<head>
    <title>MyCalculator</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            text-align: center;
        }
        h1 {
            color: #333;
        }
        #expression {
            width: 80%;
            padding: 10px;
            font-size: 18px;
            margin: 20px 0;
        }
        button {
            padding: 10px 20px;
            font-size: 16px;
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
        }
        button:hover {
            background-color: #45a049;
        }
        #result {
            margin-top: 20px;
            font-size: 24px;
            font-weight: bold;
            min-height: 30px;
        }
        .error {
            color: red;
        }
    </style>
</head>
<body>
    <h1>MyCalculator</h1>
    <p>Enter an arithmetic expression:</p>
    <input type="text" id="expression" placeholder="e.g. 1 + 2*3">
    <br>
    <button onclick="calculate()">Calculate</button>
    <div id="result"></div>

    <script>
        async function calculate() {
            const expression = document.getElementById('expression').value;
            const resultDiv = document.getElementById('result');
            
            if (!expression.trim()) {
                resultDiv.textContent = 'Please enter an expression';
                resultDiv.className = 'error';
                return;
            }
            
            try {
                const response = await fetch('/calculator', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({expression: expression})
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    resultDiv.textContent = data.result;
                    resultDiv.className = '';
                } else {
                    resultDiv.textContent = 'Error: Invalid input';
                    resultDiv.className = 'error';
                }
            } catch (error) {
                resultDiv.textContent = 'Error: Could not connect to server';
                resultDiv.className = 'error';
            }
        }
        
        // Allow pressing Enter to calculate
        document.getElementById('expression').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                calculate();
            }
        });
    </script>
</body>
</html>
"""
    
    # Write the template file
    with open("templates/index.html", "w") as f:
        f.write(template_content)
    
    # Run the app
    uvicorn.run(app, host="0.0.0.0", port=5000)