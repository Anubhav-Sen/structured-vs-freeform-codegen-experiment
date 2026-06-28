from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Optional
import uvicorn

app = FastAPI()

class LogMessage(BaseModel):
    message: str

@app.post("/log")
async def log_message(log_message: LogMessage):
    with open("logs.txt", "a") as f:
        f.write(log_message.message + "\n")
    return {"status": "success"}

@app.get("/logs")
async def get_logs():
    try:
        with open("logs.txt", "r") as f:
            logs = f.read()
        return logs
    except FileNotFoundError:
        return ""

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)