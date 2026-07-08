from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
import os

app = FastAPI()

LOG_FILE = "logs.txt"

class LogMessage(BaseModel):
    message: str

@app.post("/log")
async def log_message(log: LogMessage):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(log.message + "\n")
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to write log")

@app.get("/logs", response_class=PlainTextResponse)
async def get_logs():
    if not os.path.exists(LOG_FILE):
        return ""
    try:
        with open(LOG_FILE, "r") as f:
            logs = f.read()
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to read logs")