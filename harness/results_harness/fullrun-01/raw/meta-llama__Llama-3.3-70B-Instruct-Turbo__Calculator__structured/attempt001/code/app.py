from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI()

class CalculatorRequest(BaseModel):
    expression: str

@app.post("/calculator")
async def calculate(request: CalculatorRequest):
    try:
        result = eval(request.expression)
        return {"result": str(result)}
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)