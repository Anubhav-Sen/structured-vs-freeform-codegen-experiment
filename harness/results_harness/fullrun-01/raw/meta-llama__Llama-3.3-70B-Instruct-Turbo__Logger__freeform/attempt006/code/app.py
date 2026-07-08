from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
import os

app = FastAPI()

class LogMessage(BaseModel):
    message: str

# Create logs.txt if it does not exist
if not os.path.exists("logs.txt"):
    open("logs.txt", "w").close()

@app.post("/log")
async def log_message(log_message: LogMessage):
    with open("logs.txt", "a") as f:
        f.write(log_message.message + "\n")
    return {"message": "Logged successfully"}

@app.get("/logs")
async def get_logs():
    try:
        with open("logs.txt", "r") as f:
            logs = f.read()
        return PlainTextResponse(content=logs, media_type="text/plain")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)