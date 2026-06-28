from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
import uvicorn
from typing import Dict
import json
import os

app = FastAPI()

LOG_FILE = "logs.txt"

# Ensure the log file exists
if not os.path.exists(LOG_FILE):
    open(LOG_FILE, 'w').close()

@app.post("/log")
async def log_message(data: Dict[str, str]):
    message = data.get("message")
    if message is None:
        # If message is missing, we still want to log something or handle it
        # But per instructions, assume valid input
        pass
    else:
        with open(LOG_FILE, "a") as f:
            f.write(message + "\n")
    return {"status": "success"}

@app.get("/logs", response_class=PlainTextResponse)
async def get_logs():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            logs = f.read()
    else:
        logs = ""
    return PlainTextResponse(content=logs)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)