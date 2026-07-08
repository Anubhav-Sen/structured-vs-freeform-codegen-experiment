import os
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List
from datetime import datetime

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the services table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS services
    (service_id TEXT PRIMARY KEY, token TEXT, last_notification TEXT)
''')

# Commit the changes
conn.commit()

# Define a Pydantic model for the heartbeat request body
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

# Define a Pydantic model for the services request body
class ServicesRequest(BaseModel):
    token: str

# Define a Pydantic model for the service response
class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Define the endpoint for registering a heartbeat
@app.post("/heartbeat")
async def register_heartbeat(request: Request, heartbeat: HeartbeatRequest):
    try:
        # Check if the service exists
        cursor.execute('SELECT * FROM services WHERE service_id = ?', (heartbeat.serviceId,))
        service = cursor.fetchone()

        # If the service exists, update its last notification date
        if service:
            if service[1] != heartbeat.token:
                raise HTTPException(status_code=401, detail="Invalid token")
            cursor.execute('UPDATE services SET last_notification = ? WHERE service_id = ?', (datetime.now().isoformat(), heartbeat.serviceId))
        # If the service doesn't exist, create a new one
        else:
            cursor.execute('INSERT INTO services (service_id, token, last_notification) VALUES (?, ?, ?)', (heartbeat.serviceId, heartbeat.token, datetime.now().isoformat()))

        # Commit the changes
        conn.commit()

        # Return a successful response
        return JSONResponse(content={"message": "Heartbeat registered successfully"}, status_code=200)
    except Exception as e:
        # Return an internal server error response
        return JSONResponse(content={"message": "Internal server error"}, status_code=500)

# Define the endpoint for getting an overview of registered services
@app.post("/services")
async def get_services(request: Request, services_request: ServicesRequest):
    try:
        # Retrieve all services with the given token
        cursor.execute('SELECT service_id, last_notification FROM services WHERE token = ?', (services_request.token,))
        services = cursor.fetchall()

        # Create a list of service responses
        service_responses = []
        for service in services:
            service_response = ServiceResponse(serviceId=service[0], lastNotification=service[1])
            service_responses.append(service_response)

        # Return a successful response
        return JSONResponse(content=[service.dict() for service in service_responses], status_code=200)
    except Exception as e:
        # Return an internal server error response
        return JSONResponse(content={"message": "Internal server error"}, status_code=500)

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)