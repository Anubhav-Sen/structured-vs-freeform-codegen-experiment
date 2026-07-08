import os
import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uvicorn

# Define models based on OpenAPI spec
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

class ServiceStatus(BaseModel):
    serviceId: str
    lastNotification: str

# Initialize FastAPI app
app = FastAPI(
    title="Service Monitoring API",
    version="1.0.0",
    description="API for monitoring the status of services."
)

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    """Initialize the SQLite database with required table."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create services table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS services (
            service_id TEXT PRIMARY KEY,
            token TEXT NOT NULL,
            last_notification TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    """Initialize database when application starts."""
    init_db()

@app.post("/heartbeat", summary="Register a heartbeat for a service")
async def register_heartbeat(request: HeartbeatRequest):
    """
    Accepts a request to signify that a specific service is still alive.
    """
    try:
        # Validate input
        if not request.serviceId or not request.token:
            raise HTTPException(status_code=400, detail="Invalid request payload")
        
        # Connect to database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get current UTC time in ISO format
        current_time = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        
        # Insert or update service status
        cursor.execute('''
            INSERT OR REPLACE INTO services (service_id, token, last_notification)
            VALUES (?, ?, ?)
        ''', (request.serviceId, request.token, current_time))
        
        conn.commit()
        conn.close()
        
        return {}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services", response_model=List[ServiceStatus], summary="Get overview of registered services")
async def get_services(request: ServicesRequest):
    """
    Provides an overview of registered services and their last notification date,
    where the token of this request matches the token sent with the service request.
    """
    try:
        # Validate input
        if not request.token:
            raise HTTPException(status_code=400, detail="Invalid request payload")
        
        # Connect to database
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # This enables column access by name
        cursor = conn.cursor()
        
        # Query services with matching token
        cursor.execute('''
            SELECT service_id, last_notification
            FROM services
            WHERE token = ?
        ''', (request.token,))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert results to response format
        services = []
        for row in rows:
            services.append(ServiceStatus(
                serviceId=row["service_id"],
                lastNotification=row["last_notification"]
            ))
        
        return services
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)