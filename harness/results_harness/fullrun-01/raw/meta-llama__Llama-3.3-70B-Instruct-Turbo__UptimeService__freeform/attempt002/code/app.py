import os
import sqlite3
from fastapi import FastAPI, HTTPException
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

# Define a Pydantic model for the heartbeat request
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

# Define a Pydantic model for the services request
class ServicesRequest(BaseModel):
    token: str

# Define a Pydantic model for the service response
class ServiceResponse(BaseModel):
    serviceId: str
    lastNotification: str

# Define the endpoint for registering a heartbeat
@app.post("/heartbeat")
async def register_heartbeat(heartbeat: HeartbeatRequest):
    try:
        # Check if the service is already registered
        cursor.execute('SELECT * FROM services WHERE service_id = ?', (heartbeat.serviceId,))
        service = cursor.fetchone()
        
        if service:
            # If the service is already registered, update its last notification date
            if service[1] != heartbeat.token:
                raise HTTPException(status_code=401, detail="Invalid token")
            cursor.execute('UPDATE services SET last_notification = ? WHERE service_id = ?', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), heartbeat.serviceId))
        else:
            # If the service is not registered, insert it into the database
            cursor.execute('INSERT INTO services (service_id, token, last_notification) VALUES (?, ?, ?)', (heartbeat.serviceId, heartbeat.token, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        
        # Commit the changes
        conn.commit()
        
        # Return a 200 status code
        return {"message": "Heartbeat registered successfully"}
    
    except Exception as e:
        # If an internal server error occurs, return a 500 status code
        raise HTTPException(status_code=500, detail=str(e))

# Define the endpoint for getting the services
@app.post("/services")
async def get_services(services: ServicesRequest):
    try:
        # Query the database for services with the given token
        cursor.execute('SELECT service_id, last_notification FROM services WHERE token = ?', (services.token,))
        services_list = cursor.fetchall()
        
        # Create a list of ServiceResponse objects
        services_response = [ServiceResponse(serviceId=service[0], lastNotification=service[1]) for service in services_list]
        
        # Return a 200 status code and the list of services
        return services_response
    
    except Exception as e:
        # If an internal server error occurs, return a 500 status code
        raise HTTPException(status_code=500, detail=str(e))

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)