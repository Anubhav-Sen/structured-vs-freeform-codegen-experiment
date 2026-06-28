import os
import sqlite3
import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime as dt

app = FastAPI(title="Click Tracking API", version="1.0.0")

# Database setup
DATABASE = "db.sqlite3"

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clicks (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()

# Pydantic model for response
class Click(BaseModel):
    id: str
    timestamp: str

@app.post("/click", status_code=201)
def register_click():
    click_id = os.urandom(16).hex()
    timestamp = dt.utcnow().isoformat() + "Z"
    
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO clicks (id, timestamp) VALUES (?, ?)",
                (click_id, timestamp)
            )
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")
    
    return {"id": click_id, "timestamp": timestamp}

@app.get("/clicks", response_model=List[Click])
def retrieve_clicks(
    date: str = Query(..., description="The date to filter clicks.", example="2022-01-01"),
    direction: str = Query(..., description="Specify '<', '<=' or '>' etc. to filter clicks before, before or at or after the date.", enum=["<", ">", "<=", ">="])
):
    # Validate date format
    try:
        filter_date = dt.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
    
    # Validate direction
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction. Must be one of '<', '>', '<=', '>='.")
    
    # Build query
    if direction == "<":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp < ?"
    elif direction == "<=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp <= ?"
    elif direction == ">":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp > ?"
    elif direction == ">=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp >= ?"
    
    # Append 'T00:00:00' to the date for comparison with ISO format timestamps
    filter_datetime_str = filter_date.strftime("%Y-%m-%d") + "T00:00:00"
    
    try:
        with sqlite3.connect(DATABASE) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query, (filter_datetime_str,))
            rows = cursor.fetchall()
            
            if not rows:
                raise HTTPException(status_code=404, detail="No clicks found")
                
            return [{"id": row["id"], "timestamp": row["timestamp"]} for row in rows]
            
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid request")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)