from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI()

class LogMessage(BaseModel):
    message: str

def read_logs():
    try:
        with open("logs.txt", "r") as file:
            return file.read()
    except FileNotFoundError:
        return ""

def write_log(message: str):
    with open("logs.txt", "a") as file:
        file.write(message + "\n")

@app.post("/log")
async def log_message(log_message: LogMessage):
    write_log(log_message.message)
    return {"message": "Log message recorded successfully"}

@app.get("/logs")
async def get_logs():
    logs = read_logs()
    return {"logs": logs}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)