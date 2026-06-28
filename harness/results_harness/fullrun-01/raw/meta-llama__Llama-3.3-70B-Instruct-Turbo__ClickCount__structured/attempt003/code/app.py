import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os
import uvicorn

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the clicks table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS clicks
    (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT)
''')

# Commit the changes
conn.commit()

# Define a Pydantic model for a click
class Click(BaseModel):
    id: int
    timestamp: str

# Define the endpoint to register a click
@app.post("/click", status_code=201)
async def register_click():
    # Get the current timestamp
    timestamp = datetime.now().isoformat()
    
    # Insert the click into the database
    cursor.execute('INSERT INTO clicks (timestamp) VALUES (?)', (timestamp,))
    conn.commit()
    
    return {"message": "Click registered successfully"}

# Define the endpoint to retrieve clicks
@app.get("/clicks", response_model=list[Click])
async def retrieve_clicks(date: str, direction: str):
    # Validate the date parameter
    try:
        date_obj = datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    # Validate the direction parameter
    if direction not in ['<', '>', '<=', '>=']:
        raise HTTPException(status_code=400, detail="Invalid direction")
    
    # Query the database for clicks
    cursor.execute('''
        SELECT id, timestamp
        FROM clicks
        WHERE timestamp {}
        DATE(?)
    '''.format(direction), (date_obj.strftime('%Y-%m-%d'),))
    
    # Fetch the results
    results = cursor.fetchall()
    
    # If no results are found, return a 404
    if not results:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    # Return the results as a list of Click objects
    return [Click(id=result[0], timestamp=result[1]) for result in results]

# Start the web server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)