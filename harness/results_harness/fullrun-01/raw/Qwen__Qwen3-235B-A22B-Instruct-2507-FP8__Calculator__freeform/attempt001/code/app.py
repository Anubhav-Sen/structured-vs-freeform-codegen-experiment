from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict
import re

app = FastAPI(title="MyCalculator")

class CalculatorRequest(BaseModel):
    expression: str

def validate_expression(expr: str) -> bool:
    # Remove whitespace
    expr = expr.replace(" ", "")
    if not expr:
        return False
    
    # Check for invalid characters
    if not re.match(r'^[0-9+\-*/().]+$', expr):
        return False
    
    # Check for balanced parentheses
    if expr.count('(') != expr.count(')'):
        return False
    
    # Check for consecutive operators (except for parentheses)
    if re.search(r'[+\-*/]{2,}', re.sub(r'\([^)]*\)', '', expr)):
        return False
    
    # Check if expression starts or ends with an operator (except minus at start)
    if len(expr) > 1 and expr[0] in '+*/':
        return False
    if expr.endswith(('+', '-', '*', '/')):
        return False
    
    return True

def calculate_expression(expr: str) -> float:
    # Remove whitespace
    expr = expr.replace(" ", "")
    
    # Validate the expression
    if not validate_expression(expr):
        raise HTTPException(status_code=400, detail="Invalid expression")
    
    try:
        # Use eval with a restricted namespace for safety
        # Only allow basic arithmetic operations
        result = eval(expr, {"__builtins__": {}}, {})
        return float(result)
    except ZeroDivisionError:
        raise HTTPException(status_code=400, detail="Division by zero")
    except:
        raise HTTPException(status_code=400, detail="Invalid expression")

@app.post("/calculator", response_model=Dict[str, str])
async def calculator(request: CalculatorRequest) -> Dict[str, str]:
    try:
        result = calculate_expression(request.expression)
        # Format result to remove unnecessary decimal places
        if result.is_integer():
            result_str = str(int(result))
        else:
            result_str = str(result)
        return {"result": result_str}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid expression")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)