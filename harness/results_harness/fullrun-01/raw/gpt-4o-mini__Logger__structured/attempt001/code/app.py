from fastapi import FastAPI, HTTPException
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
        return {"message": "Log message successful"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs")
async def retrieve_logs():
    if not os.path.exists(LOG_FILE):
        return ""
    
    try:
        with open(LOG_FILE, "r") as f:
            logs = f.read()
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)