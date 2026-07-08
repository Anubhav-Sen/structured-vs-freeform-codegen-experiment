import sqlite3
from fastapi import FastAPI, HTTPException, Request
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
    (service_id TEXT PRIMARY KEY, token TEXT, last_notification TEXT)
''')
conn.commit()

# Define the request body models
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

class ServicesRequest(BaseModel):
    token: str

# Define the response models
class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Define the endpoint to register a heartbeat for a service
@app.post("/heartbeat")
async def register_heartbeat(request: HeartbeatRequest):
    try:
        # Get the current time
        current_time = datetime.now().isoformat()
        
        # Check if the service already exists
        cursor.execute('SELECT * FROM services WHERE service_id = ?', (request.serviceId,))
        service = cursor.fetchone()
        
        # If the service exists, update its last notification time
        if service:
            if service[1] != request.token:
                raise HTTPException(status_code=400, detail="Invalid token for service")
            cursor.execute('UPDATE services SET last_notification = ? WHERE service_id = ?', (current_time, request.serviceId))
        # If the service doesn't exist, create a new record
        else:
            cursor.execute('INSERT INTO services (service_id, token, last_notification) VALUES (?, ?, ?)', (request.serviceId, request.token, current_time))
        
        # Commit the changes
        conn.commit()
        
        # Return a 200 response
        return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        # Rollback the changes and raise a 500 error
        conn.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")

# Define the endpoint to get an overview of registered services
@app.post("/services")
async def get_services(request: ServicesRequest):
    try:
        # Query the services table for services with the given token
        cursor.execute('SELECT service_id, last_notification FROM services WHERE token = ?', (request.token,))
        services = cursor.fetchall()
        
        # Create a list of service responses
        service_responses = []
        for service in services:
            service_responses.append(ServiceResponse(serviceId=service[0], lastNotification=service[1]))
        
        # Return a 200 response with the list of services
        return service_responses
    except Exception as e:
        # Raise a 500 error
        raise HTTPException(status_code=500, detail="Internal server error")

# Run the application
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)