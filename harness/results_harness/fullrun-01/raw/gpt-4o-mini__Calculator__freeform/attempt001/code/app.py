from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import re

app = FastAPI()

class Expression(BaseModel):
    expression: str

@app.post("/calculator")
async def calculate(expression: Expression):
    expr = expression.expression
    # Validate the expression using a regex to allow only numbers and basic operators
    if not re.match(r'^[\d\s\+\-\*\/\(\)]+$', expr):
        raise HTTPException(status_code=400, detail="Invalid input expression")
    
    try:
        # Evaluate the expression safely
        result = eval(expr)
        return {"result": str(result)}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input expression")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)