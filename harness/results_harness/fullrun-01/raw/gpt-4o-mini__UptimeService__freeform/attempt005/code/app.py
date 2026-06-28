import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS services (
                serviceId TEXT NOT NULL,
                token TEXT NOT NULL,
                lastNotification TEXT NOT NULL,
                PRIMARY KEY (serviceId, token)
            )
        ''')
        conn.commit()

# Pydantic models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceOverview(BaseModel):
    serviceId: str
    lastNotification: str

# Initialize the database
init_db()

@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
                ON CONFLICT(serviceId, token) DO UPDATE SET
                lastNotification=excluded.lastNotification
            ''', (request.serviceId, request.token, datetime.utcnow().isoformat()))
            conn.commit()
        return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.post("/services", response_model=List[ServiceOverview])
async def get_services(request: ServicesRequest):
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT serviceId, lastNotification FROM services
                WHERE token = ?
            ''', (request.token,))
            services = cursor.fetchall()
            return [{"serviceId": serviceId, "lastNotification": lastNotification} for serviceId, lastNotification in services]
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)