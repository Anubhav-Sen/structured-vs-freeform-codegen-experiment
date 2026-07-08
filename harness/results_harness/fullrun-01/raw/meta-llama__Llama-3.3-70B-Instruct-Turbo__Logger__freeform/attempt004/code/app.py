from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI()

class LogMessage(BaseModel):
    message: str

@app.post("/log")
async def log_message(log_message: LogMessage):
    try:
        with open("logs.txt", "a") as file:
            file.write(log_message.message + "\n")
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs")
async def get_logs():
    try:
        with open("logs.txt", "r") as file:
            logs = file.readlines()
            return {"logs": [log.strip() for log in logs]}
    except FileNotFoundError:
        return {"logs": []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)