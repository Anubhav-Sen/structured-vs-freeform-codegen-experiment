import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime

# Create a FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the services table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS services
    (service_id TEXT PRIMARY KEY, token TEXT, last_notification TEXT)
''')
conn.commit()

# Define the request body model for the /heartbeat endpoint
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

# Define the request body model for the /services endpoint
class ServicesRequest(BaseModel):
    token: str

# Define the response model for the /services endpoint
class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Define the /heartbeat endpoint
@app.post("/heartbeat")
async def heartbeat(request: HeartbeatRequest):
    try:
        # Check if the service exists
        cursor.execute('SELECT * FROM services WHERE service_id = ?', (request.serviceId,))
        service = cursor.fetchone()
        
        # If the service exists, update its last notification date
        if service:
            if service[1] != request.token:
                raise HTTPException(status_code=401, detail="Invalid token")
            cursor.execute('UPDATE services SET last_notification = ? WHERE service_id = ?', (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request.serviceId))
        # If the service doesn't exist, create it
        else:
            cursor.execute('INSERT INTO services (service_id, token, last_notification) VALUES (?, ?, ?)', (request.serviceId, request.token, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        return {"message": "Heartbeat registered successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Define the /services endpoint
@app.post("/services")
async def services(request: ServicesRequest):
    try:
        # Get all services with the given token
        cursor.execute('SELECT service_id, last_notification FROM services WHERE token = ?', (request.token,))
        services = cursor.fetchall()
        
        # Create a list of ServiceResponse objects
        response = []
        for service in services:
            response.append(ServiceResponse(serviceId=service[0], lastNotification=service[1]))
        
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)