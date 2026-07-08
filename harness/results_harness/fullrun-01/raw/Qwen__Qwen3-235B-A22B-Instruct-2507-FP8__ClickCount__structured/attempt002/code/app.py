import os
import sqlite3
import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime as dt

# Initialize FastAPI app
app = FastAPI(title="Click Tracking API", version="1.0.0")

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clicks (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()

# Call init_db to ensure the database and table exist
init_db()

# Generate a unique ID for each click
def generate_id() -> str:
    return os.urandom(16).hex()

# Model for the Click
class Click(BaseModel):
    id: str
    timestamp: str

# POST /click - Register a click
@app.post("/click", status_code=201)
def register_click():
    click_id = generate_id()
    timestamp = dt.utcnow().isoformat() + "Z"  # Use UTC time in ISO format with Z suffix
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO clicks (id, timestamp) VALUES (?, ?)",
                (click_id, timestamp)
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    return None

# GET /clicks - Retrieve clicks filtered by date and direction
@app.get("/clicks", response_model=List[Click])
def retrieve_clicks(
    date: str = Query(..., description="The date to filter clicks.", example="2022-01-01"),
    direction: str = Query(..., description="Specify '<', '<=' or '>' etc. to filter clicks before, before or at or after the date.", enum=["<", ">", "<=", ">="])
):
    # Validate and parse the date
    try:
        filter_date = dt.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
    
    # Validate direction
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction. Must be one of '<', '>', '<=', '>='.")
    
    # Build the SQL query based on direction
    if direction == "<":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp < ?"
    elif direction == "<=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp <= ?"
    elif direction == ">":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp > ?"
    elif direction == ">=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp >= ?"
    
    # Append 'T00:00:00' to the date to compare with timestamp (ISO format)
    filter_datetime_str = filter_date.strftime("%Y-%m-%d") + "T00:00:00"
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(query, (filter_datetime_str,))
            rows = cursor.fetchall()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    # Format the response
    clicks = []
    for row in rows:
        clicks.append(Click(id=row[0], timestamp=row[1]))
    
    return clicks

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)