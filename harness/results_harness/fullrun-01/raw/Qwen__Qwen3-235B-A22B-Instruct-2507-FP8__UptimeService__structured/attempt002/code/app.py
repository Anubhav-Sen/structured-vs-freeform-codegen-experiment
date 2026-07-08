import os
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from starlette.responses import JSONResponse

# Initialize FastAPI app
app = FastAPI(title="Service Monitoring API", version="1.0.0")

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create table for storing service heartbeats
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS services (
                serviceId TEXT PRIMARY KEY,
                token TEXT NOT NULL,
                lastNotification TEXT NOT NULL
            )
        """)
        conn.commit()

# Initialize the database
init_db()

# Pydantic models for request bodies
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    """
    Register a heartbeat for a service.
    """
    try:
        service_id = request.serviceId
        token = request.token

        if not service_id or not token:
            raise HTTPException(status_code=400, detail="Invalid request payload")

        # Update or insert service with current timestamp
        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
            """, (service_id, token, current_time))
            conn.commit()

        return JSONResponse(status_code=200, content={})

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services", response_model=List[Dict[str, Any]])
async def get_services(request: ServicesRequest):
    """
    Get overview of registered services for a given token.
    """
    try:
        token = request.token
        if not token:
            raise HTTPException(status_code=400, detail="Invalid request payload")

        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row  # To return dicts
            cursor = conn.cursor()
            cursor.execute("""
                SELECT serviceId, lastNotification
                FROM services
                WHERE token = ?
            """, (token,))
            rows = cursor.fetchall()

        # Convert rows to list of dicts
        services = [dict(row) for row in rows]
        return JSONResponse(status_code=200, content=services)

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)