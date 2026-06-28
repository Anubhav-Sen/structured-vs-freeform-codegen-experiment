import sqlite3
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import List
import os
import uvicorn

# Define the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the services table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS services
    (service_id TEXT PRIMARY KEY, token TEXT, last_notification TEXT)
''')
conn.commit()

# Define the FastAPI application
app = FastAPI()

# Define the request body models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class GetServicesRequest(BaseModel):
    token: str

# Define the response models
class ServiceStatus(BaseModel):
    serviceId: str
    lastNotification: str

# Define the endpoint to register a heartbeat for a service
@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        # Check if the service is already registered
        cursor.execute('SELECT * FROM services WHERE service_id = ?', (request.serviceId,))
        service = cursor.fetchone()
        
        if service:
            # Update the last notification time if the token matches
            if service[1] == request.token:
                cursor.execute('UPDATE services SET last_notification = CURRENT_TIMESTAMP WHERE service_id = ?', (request.serviceId,))
                conn.commit()
                return {"message": "Heartbeat registered successfully"}
            else:
                raise HTTPException(status_code=401, detail="Invalid token")
        else:
            # Insert a new service if it's not registered
            cursor.execute('INSERT INTO services (service_id, token, last_notification) VALUES (?, ?, CURRENT_TIMESTAMP)', (request.serviceId, request.token))
            conn.commit()
            return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# Define the endpoint to get an overview of registered services
@app.post("/services")
async def get_services(request: GetServicesRequest):
    try:
        # Get all services with the matching token
        cursor.execute('SELECT service_id, last_notification FROM services WHERE token = ?', (request.token,))
        services = cursor.fetchall()
        
        # Return the services with their last notification time
        return [{"serviceId": service[0], "lastNotification": service[1]} for service in services]
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# Start the web server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)