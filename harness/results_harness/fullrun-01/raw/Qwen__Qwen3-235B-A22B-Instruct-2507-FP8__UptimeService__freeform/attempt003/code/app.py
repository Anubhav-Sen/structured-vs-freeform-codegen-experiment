import sqlite3
import os
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uvicorn

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS services (
                serviceId TEXT NOT NULL,
                token TEXT NOT NULL,
                lastNotification TEXT NOT NULL,
                PRIMARY KEY (serviceId, token)
            )
        """)
        conn.commit()

init_db()

class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

@app.post("/heartbeat")
async def heartbeat(request: HeartbeatRequest):
    try:
        service_id = request.serviceId
        token = request.token

        if not service_id or not token:
            raise HTTPException(status_code=400, detail="Invalid payload")

        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
            """, (service_id, token, current_time))
            conn.commit()

        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services", response_model=List[ServiceResponse])
async def get_services(request: ServicesRequest):
    try:
        token = request.token
        if not token:
            raise HTTPException(status_code=400, detail="Invalid payload")

        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT serviceId, lastNotification
                FROM services
                WHERE token = ?
            """, (token,))
            rows = cursor.fetchall()

        services = [
            ServiceResponse(serviceId=row["serviceId"], lastNotification=row["lastNotification"])
            for row in rows
        ]

        return services
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)