from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
import uvicorn

app = FastAPI()

class LogMessage(BaseModel):
    message: str

# Create the log file if it doesn't exist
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
    return Response(status_code=200)

@app.get("/logs")
async def get_logs():
    try:
        with open("logs.txt", "r") as f:
            logs = f.read()
        return Response(content=logs, media_type="text/plain")
    except Exception as e:
        return Response(content=str(e), status_code=500)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)