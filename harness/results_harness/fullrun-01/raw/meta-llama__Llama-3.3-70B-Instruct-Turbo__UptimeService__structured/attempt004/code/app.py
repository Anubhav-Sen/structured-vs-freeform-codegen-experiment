import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os
import uvicorn

# Create a FastAPI application
app = FastAPI()

# Define the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the services table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS services
    (service_id TEXT, token TEXT, last_notification TEXT, PRIMARY KEY (service_id, token))
''')
conn.commit()

# Define the request and response models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServiceOverviewRequest(BaseModel):
    token: str

class ServiceOverviewResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Define the API endpoints
@app.post("/heartbeat")
async def register_heartbeat(heartbeat: HeartbeatRequest):
    try:
        # Insert or update the service record
        cursor.execute('''
            INSERT OR REPLACE INTO services (service_id, token, last_notification)
            VALUES (?, ?, ?)
        ''', (heartbeat.serviceId, heartbeat.token, datetime.now().isoformat()))
        conn.commit()
        return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        # Log the error and return a 500 response
        print(f"Error registering heartbeat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/services")
async def get_service_overview(service_overview: ServiceOverviewRequest):
    try:
        # Query the services table for the given token
        cursor.execute('''
            SELECT service_id, last_notification
            FROM services
            WHERE token = ?
        ''', (service_overview.token,))
        services = cursor.fetchall()
        # Return the services as a JSON array
        return [{"serviceId": service[0], "lastNotification": service[1]} for service in services]
    except Exception as e:
        # Log the error and return a 500 response
        print(f"Error getting service overview: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Start the web server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)