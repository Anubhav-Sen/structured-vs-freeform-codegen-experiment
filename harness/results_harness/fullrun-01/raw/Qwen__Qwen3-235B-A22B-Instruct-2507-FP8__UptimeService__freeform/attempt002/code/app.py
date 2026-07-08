import sqlite3
import os
import json
from datetime import datetime
from typing import List, Dict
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
            CREATE TABLE IF NOT EXISTS services (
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

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/heartbeat")
async def heartbeat(request: HeartbeatRequest):
    try:
        service_id = request.serviceId
        token = request.token

        if not service_id or not token:
            raise HTTPException(status_code=400, detail="Invalid payload")

        # Update or insert service with current timestamp
        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
            """, (service_id, token, current_time))
            conn.commit()

        return JSONResponse(status_code=200, content={"message": "Heartbeat registered successfully"})

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services")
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

        result = [
            {"serviceId": row["serviceId"], "lastNotification": row["lastNotification"]}
            for row in rows
        ]

        return JSONResponse(status_code=200, content=result)

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)