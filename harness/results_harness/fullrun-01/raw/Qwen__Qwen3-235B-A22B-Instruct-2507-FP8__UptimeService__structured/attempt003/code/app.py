import os
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uvicorn

# Initialize FastAPI app
app = FastAPI(title="Service Monitoring API", version="1.0.0")

# Database file
DB_FILE = "db.sqlite3"

# Ensure the database is initialized
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # Create table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS services (
            serviceId TEXT NOT NULL,
            token TEXT NOT NULL,
            lastNotification TEXT NOT NULL,
            PRIMARY KEY (serviceId, token)
        )
    """)
    conn.commit()
    conn.close()

# Initialize the database on startup
init_db()

# Request models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceStatus(BaseModel):
    serviceId: str
    lastNotification: str

# Helper to get database connection
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # This allows us to access columns by name
    return conn

# POST /heartbeat
@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        service_id = request.serviceId
        token = request.token

        if not service_id or not token:
            raise HTTPException(status_code=400, detail="Invalid request payload")

        conn = get_db()
        cursor = conn.cursor()

        # Insert or update the service's last notification time
        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        cursor.execute("""
            INSERT INTO services (serviceId, token, lastNotification)
            VALUES (?, ?, ?)
            ON CONFLICT(serviceId, token) DO UPDATE SET lastNotification = ?
        """, (service_id, token, current_time, current_time))

        conn.commit()
        conn.close()

        return {"message": "Heartbeat registered successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# POST /services
@app.post("/services", response_model=List[ServiceStatus])
async def get_services(request: ServicesRequest):
    try:
        token = request.token
        if not token:
            raise HTTPException(status_code=400, detail="Invalid request payload")

        conn = get_db()
        cursor = conn.cursor()

        # Query all services with the given token
        cursor.execute("""
            SELECT serviceId, lastNotification
            FROM services
            WHERE token = ?
        """, (token,))
        
        rows = cursor.fetchall()
        conn.close()

        # Build response
        services = []
        for row in rows:
            services.append({
                "serviceId": row["serviceId"],
                "lastNotification": row["lastNotification"]
            })

        return services

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# Run the server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)