import os
import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

# Create a connection to the SQLite database
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models for request and response
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Create the services table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS services (
                serviceId TEXT PRIMARY KEY,
                token TEXT NOT NULL,
                lastNotification TEXT NOT NULL
            )
        ''')
        conn.commit()

# Endpoint to register a heartbeat
@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        with get_db_connection() as conn:
            conn.execute('''
                INSERT INTO services (serviceId, token, lastNotification)
                VALUES (?, ?, ?)
                ON CONFLICT(serviceId) DO UPDATE SET
                token=excluded.token,
                lastNotification=excluded.lastNotification
            ''', (request.serviceId, request.token, datetime.now().isoformat()))
            conn.commit()
        return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

# Endpoint to get an overview of registered services
@app.post("/services", response_model=List[ServiceResponse])
async def get_services(request: ServicesRequest):
    try:
        with get_db_connection() as conn:
            services = conn.execute('''
                SELECT serviceId, lastNotification FROM services
                WHERE token = ?
            ''', (request.token,)).fetchall()
            return [{"serviceId": row["serviceId"], "lastNotification": row["lastNotification"]} for row in services]
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

# Initialize the database
init_db()

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)