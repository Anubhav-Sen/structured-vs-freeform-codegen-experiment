import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import uvicorn

# Initialize FastAPI app
app = FastAPI()

# Database file
DB_FILE = "db.sqlite3"

# Ensure the database is initialized
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        # Create clicks table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()

# Model for click response
class ClickResponse(BaseModel):
    id: str
    timestamp: str

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# POST /click - Register a new click
@app.post("/click", status_code=201)
def register_click():
    try:
        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO clicks (timestamp) VALUES (?)", (timestamp,))
            conn.commit()
            click_id = cursor.lastrowid
        return {"id": str(click_id), "timestamp": timestamp}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# GET /clicks - Retrieve clicks based on date and direction
@app.get("/clicks", response_model=List[ClickResponse], status_code=200)
def get_clicks(
    date: str = Query(..., description="Date to filter clicks (format: YYYY-MM-DD)"),
    direction: str = Query(..., description='Comparison operator: "<", ">", "<=", or ">="')
):
    # Validate direction
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction parameter")

    # Validate date format
    try:
        filter_date = datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format, expected YYYY-MM-DD")

    # Map direction to SQL operator
    op_map = {
        "<": "<",
        ">": ">",
        "<=": "<=",
        ">=": ">="
    }
    operator = op_map[direction]

    # Query database
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # We compare only the date part of the timestamp
            query = f"SELECT id, timestamp FROM clicks WHERE DATE(timestamp) {operator} DATE(?)"
            cursor.execute(query, (date,))
            rows = cursor.fetchall()

        # If no clicks found, return 404
        if not rows:
            raise HTTPException(status_code=404, detail="No clicks found")

        # Format response
        result = [
            ClickResponse(id=str(row[0]), timestamp=row[1])
            for row in rows
        ]
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# Run the app with uvicorn
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)