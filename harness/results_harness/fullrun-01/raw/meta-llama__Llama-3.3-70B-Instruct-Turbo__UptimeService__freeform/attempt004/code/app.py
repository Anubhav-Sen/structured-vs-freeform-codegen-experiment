import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os
import uvicorn

# Create a FastAPI application
app = FastAPI()

# Define the structure of the request body for the /heartbeat endpoint
class HeartbeatRequest(BaseModel):
    serviceId: str
    token: str

# Define the structure of the request body for the /services endpoint
class ServicesRequest(BaseModel):
    token: str

# Define the structure of the response for the /services endpoint
class ServiceOverview(BaseModel):
    serviceId: str
    lastNotification: str

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the services table if it does not exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS services
    (serviceId TEXT, token TEXT, lastNotification TEXT, PRIMARY KEY (serviceId, token))
''')

# Commit the changes
conn.commit()

# Define the /heartbeat endpoint
@app.post("/heartbeat")
async def heartbeat(request: HeartbeatRequest):
    try:
        # Get the current time
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Insert or update the service record
        cursor.execute('''
            INSERT OR REPLACE INTO services (serviceId, token, lastNotification)
            VALUES (?, ?, ?)
        ''', (request.serviceId, request.token, current_time))
        
        # Commit the changes
        conn.commit()
        
        # Return a 200 status code
        return {"message": "Heartbeat registered successfully"}
    
    except Exception as e:
        # Log the error
        print(f"Error: {e}")
        
        # Return a 500 status code
        raise HTTPException(status_code=500, detail="Internal Server Error")

# Define the /services endpoint
@app.post("/services")
async def services(request: ServicesRequest):
    try:
        # Query the services table for services with the matching token
        cursor.execute('''
            SELECT serviceId, lastNotification
            FROM services
            WHERE token = ?
        ''', (request.token,))
        
        # Fetch all the rows
        rows = cursor.fetchall()
        
        # Create a list of ServiceOverview objects
        services = [ServiceOverview(serviceId=row[0], lastNotification=row[1]) for row in rows]
        
        # Return a 200 status code with the list of services
        return services
    
    except Exception as e:
        # Log the error
        print(f"Error: {e}")
        
        # Return a 500 status code
        raise HTTPException(status_code=500, detail="Internal Server Error")

# Start the web server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)