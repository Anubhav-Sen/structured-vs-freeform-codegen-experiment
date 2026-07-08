import sqlite3
import os
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from fastapi.responses import JSONResponse

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heartbeats (
                serviceId TEXT PRIMARY KEY,
                token TEXT NOT NULL,
                lastNotification TEXT NOT NULL
            )
        """)
        conn.commit()

# Pydantic models for request bodies
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceStatus(BaseModel):
    serviceId: str
    lastNotification: str

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        service_id = request.serviceId
        token = request.token

        if not service_id or not token:
            raise HTTPException(status_code=400, detail="Invalid payload")

        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO heartbeats (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
            """, (service_id, token, current_time))
            conn.commit()

        return JSONResponse(status_code=200, content={})

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services", response_model=List[ServiceStatus])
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
                FROM heartbeats
                WHERE token = ?
            """, (token,))
            rows = cursor.fetchall()

        services = []
        for row in rows:
            services.append({
                "serviceId": row["serviceId"],
                "lastNotification": row["lastNotification"]
            })

        return JSONResponse(status_code=200, content=services)

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)