from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any

app = FastAPI()

class CalculatorRequest(BaseModel):
    expression: str

def calculate(expression: str) -> Any:
    try:
        return eval(expression)
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input expression") from e

@app.post("/calculator")
async def calculator(request: CalculatorRequest):
    result = calculate(request.expression)
    return {"result": str(result)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)