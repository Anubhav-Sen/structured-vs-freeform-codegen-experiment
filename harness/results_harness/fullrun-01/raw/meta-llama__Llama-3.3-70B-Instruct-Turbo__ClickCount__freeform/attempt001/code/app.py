import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os
import uvicorn

# Define the FastAPI application
app = FastAPI()

# Define the Click model
class Click(BaseModel):
    id: str
    timestamp: str

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the clicks table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS clicks
    (id TEXT PRIMARY KEY, timestamp TEXT)
''')
conn.commit()

# Define the endpoint to register a click
@app.post("/click", status_code=201)
async def register_click(click: Click):
    # Insert the click into the database
    cursor.execute('INSERT INTO clicks (id, timestamp) VALUES (?, ?)', (click.id, click.timestamp))
    conn.commit()
    return {"message": "Click registered successfully"}

# Define the endpoint to retrieve clicks
@app.get("/clicks", status_code=200)
async def retrieve_clicks(date: str, direction: str):
    # Validate the date and direction parameters
    try:
        date_obj = datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")

    if direction not in ['<', '>', '<=', '>=']:
        raise HTTPException(status_code=400, detail="Invalid direction")

    # Query the database for clicks based on the date and direction
    if direction == '<':
        cursor.execute('SELECT id, timestamp FROM clicks WHERE timestamp < ?', (date_obj.strftime('%Y-%m-%d') + ' 00:00:00',))
    elif direction == '>':
        cursor.execute('SELECT id, timestamp FROM clicks WHERE timestamp > ?', (date_obj.strftime('%Y-%m-%d') + ' 23:59:59',))
    elif direction == '<=':
        cursor.execute('SELECT id, timestamp FROM clicks WHERE timestamp <= ?', (date_obj.strftime('%Y-%m-%d') + ' 23:59:59',))
    elif direction == '>=':
        cursor.execute('SELECT id, timestamp FROM clicks WHERE timestamp >= ?', (date_obj.strftime('%Y-%m-%d') + ' 00:00:00',))

    # Fetch the results
    results = cursor.fetchall()

    # If no results are found, return a 404 status code
    if not results:
        raise HTTPException(status_code=404, detail="No clicks found")

    # Return the results as a JSON array of click objects
    return [{"id": result[0], "timestamp": result[1]} for result in results]

# Start the web server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)