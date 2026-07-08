from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict
import uvicorn
import re

app = FastAPI(
    title="MyCalculator",
    description="MyCalculator is a simple webapp that lets users do easy math",
    version="1.0.11"
)

# Add CORS middleware to allow all origins (since it's a calculator web app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CalculateRequest(BaseModel):
    expression: str

def validate_expression(expr: str) -> bool:
    # Remove whitespace
    expr = expr.replace(" ", "")
    
    # Check if the expression contains only allowed characters
    if not re.fullmatch(r'^[0-9+\-*/().]+$', expr):
        return False
    
    # Check for balanced parentheses
    if expr.count('(') != expr.count(')'):
        return False
    
    # Check for empty parentheses
    if '()' in expr:
        return False
    
    # Check for operators at the beginning (except minus) or end
    if len(expr) == 0:
        return False
        
    if len(expr) > 0 and expr[0] not in '0123456789-(':
        return False
        
    if len(expr) > 0 and expr[-1] in '+-*/':
        return False
    
    # Check for consecutive operators (except for --, +-, etc. after opening parenthesis or at start)
    for i in range(len(expr) - 1):
        if expr[i] in '+-*/' and expr[i+1] in '*/':
            return False
        if expr[i] in '+*/' and expr[i+1] == ')':
            return False
        if expr[i] == '(' and expr[i+1] in '*/':
            return False
    
    return True

@app.post("/calculator", response_model=Dict[str, str])
async def calculate(request: CalculateRequest):
    expression = request.expression.strip()
    
    # Validate the expression
    if not validate_expression(expression):
        raise HTTPException(status_code=400, detail="Invalid input")
    
    try:
        # Use eval with a restricted namespace to prevent code injection
        # Only allow basic math operations
        result = eval(
            expression,
            {"__builtins__": {}},
            {}
        )
        
        # Convert to float first to handle decimal points, then to string
        # This ensures consistent formatting
        result_float = float(result)
        
        # Format the result - remove trailing zeros if it's a whole number
        if result_float.is_integer():
            result_str = str(int(result_float))
        else:
            result_str = str(result_float)
            
        return {"result": result_str}
        
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)