from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

app = FastAPI()

class LogMessage(BaseModel):
    message: str

# Create a log file if it doesn't exist
try:
    with open("logs.txt", "r") as f:
        pass
except FileNotFoundError:
    with open("logs.txt", "w") as f:
        pass

@app.post("/log")
async def log_message(log_message: LogMessage):
    with open("logs.txt", "a") as f:
        f.write(log_message.message + "\n")
    return {"message": "Log message recorded successfully"}

@app.get("/logs")
async def get_logs():
    try:
        with open("logs.txt", "r") as f:
            logs = f.read()
        return {"logs": logs}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)