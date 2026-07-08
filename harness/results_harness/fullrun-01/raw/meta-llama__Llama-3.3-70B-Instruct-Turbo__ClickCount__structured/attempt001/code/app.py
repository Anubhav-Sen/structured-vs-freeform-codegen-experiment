import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os
from typing import List

# Create a FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the clicks table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS clicks
    (id TEXT PRIMARY KEY, timestamp TEXT)
''')

# Define a Pydantic model for the Click
class Click(BaseModel):
    id: str
    timestamp: str

# Define a Pydantic model for the Clicks response
class ClicksResponse(BaseModel):
    clicks: List[Click]

# Endpoint to register a click
@app.post("/click", status_code=201)
async def register_click():
    # Generate a unique id for the click
    click_id = os.environ.get('APP_SECRET') + str(datetime.now().timestamp())
    
    # Insert the click into the database
    cursor.execute('INSERT INTO clicks (id, timestamp) VALUES (?, ?)', (click_id, datetime.now().isoformat()))
    conn.commit()
    
    return {"message": "Click registered successfully"}

# Endpoint to retrieve clicks
@app.get("/clicks", response_model=ClicksResponse)
async def retrieve_clicks(date: str, direction: str):
    # Validate the date parameter
    try:
        date_obj = datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Please use YYYY-MM-DD.")
    
    # Validate the direction parameter
    if direction not in ['<', '>', '<=', '>=']:
        raise HTTPException(status_code=400, detail="Invalid direction. Please use <, >, <= or >=")
    
    # Retrieve the clicks from the database
    cursor.execute('''
        SELECT id, timestamp
        FROM clicks
        WHERE timestamp {} ?
    '''.format(direction), (date_obj.isoformat() + 'T00:00:00',))
    rows = cursor.fetchall()
    
    # If no clicks are found, return a 404
    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    # Convert the rows to a list of Click objects
    clicks = [Click(id=row[0], timestamp=row[1]) for row in rows]
    
    return {"clicks": clicks}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)