import os
import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.responses import JSONResponse

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "default_secret")

# Initialize FastAPI
app = FastAPI()

# Database setup
DB_NAME = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS services (
                serviceId TEXT PRIMARY KEY,
                token TEXT NOT NULL,
                lastNotification TEXT
            )
        ''')
        conn.commit()

init_db()

# Pydantic models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceOverview(BaseModel):
    serviceId: str
    lastNotification: str

@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
                ON CONFLICT(serviceId) DO UPDATE SET
                lastNotification = ?
            ''', (request.serviceId, request.token, datetime.utcnow().isoformat(), datetime.utcnow().isoformat()))
            conn.commit()
        return JSONResponse(status_code=200, content={"message": "Heartbeat registered successfully."})
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail="Internal server error.")

@app.post("/services")
async def get_services(request: ServicesRequest):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT serviceId, lastNotification FROM services WHERE token = ?', (request.token,))
            services = cursor.fetchall()
            service_overview = [ServiceOverview(serviceId=row[0], lastNotification=row[1] or "No notifications yet") for row in services]
        return JSONResponse(status_code=200, content=service_overview)
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail="Internal server error.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)