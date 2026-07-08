import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os

# Create a FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS clicks
             (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT)''')

# Commit the changes
conn.commit()

# Define a Pydantic model for the click data
class Click(BaseModel):
    id: int
    timestamp: str

# Define a function to register a click
@app.post("/click", status_code=201)
def register_click():
    # Get the current timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Insert the click into the database
    c.execute("INSERT INTO clicks (timestamp) VALUES (?)", (timestamp,))
    conn.commit()
    
    return {"message": "Click registered successfully"}

# Define a function to retrieve clicks based on a date filter
@app.get("/clicks", response_model=list[Click])
def retrieve_clicks(date: str, direction: str):
    # Check if the direction is valid
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction")
    
    # Check if the date is in the correct format
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    # Query the database based on the date filter
    if direction == "<":
        c.execute("SELECT id, timestamp FROM clicks WHERE timestamp < ?", (date + " 00:00:00",))
    elif direction == ">":
        c.execute("SELECT id, timestamp FROM clicks WHERE timestamp > ?", (date + " 23:59:59",))
    elif direction == "<=":
        c.execute("SELECT id, timestamp FROM clicks WHERE timestamp <= ?", (date + " 23:59:59",))
    elif direction == ">=":
        c.execute("SELECT id, timestamp FROM clicks WHERE timestamp >= ?", (date + " 00:00:00",))
    
    # Fetch the results
    results = c.fetchall()
    
    # If no results are found, raise a 404 error
    if not results:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    # Return the results as a list of Click objects
    return [{"id": result[0], "timestamp": result[1]} for result in results]

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)