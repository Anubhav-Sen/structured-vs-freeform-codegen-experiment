from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="LoggingAPI", version="1.0.11")

LOG_FILE = "logs.txt"

class LogRequest(BaseModel):
    message: str

@app.post("/log")
async def log_message(log_request: LogRequest):
    with open(LOG_FILE, "a") as f:
        f.write(log_request.message + "\n")
    return {"status": "success"}

@app.get("/logs", response_class=PlainTextResponse)
async def get_logs():
    try:
        with open(LOG_FILE, "r") as f:
            logs = f.read()
    except FileNotFoundError:
        logs = ""
    return logs

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)