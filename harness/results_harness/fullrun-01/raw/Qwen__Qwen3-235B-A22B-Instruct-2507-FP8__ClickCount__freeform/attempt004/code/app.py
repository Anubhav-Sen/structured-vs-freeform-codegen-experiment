import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from contextlib import contextmanager

# Database setup
DATABASE_PATH = "db.sqlite3"

# Create the database and table if they don't exist
def init_db():
    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()

# Pydantic model for click response
class ClickResponse(BaseModel):
    id: str
    timestamp: str

app = FastAPI()

@app.on_event("startup")
def startup_event():
    init_db()

@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        yield conn
    finally:
        conn.close()

@app.post("/click", status_code=201)
def register_click():
    try:
        with get_db() as conn:
            timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO clicks (timestamp) VALUES (?)", (timestamp,))
            conn.commit()
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
    return

@app.get("/clicks", response_model=List[ClickResponse], status_code=200)
def get_clicks(
    date: str = Query(...),
    direction: str = Query(...)
):
    # Validate direction
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction parameter")

    # Validate date format
    try:
        filter_date = datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")

    # Build query based on direction
    operator_map = {
        "<": "<",
        ">": ">",
        "<=": "<=",
        ">=": ">="
    }
    operator = operator_map[direction]

    with get_db() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        # Use string comparison since timestamp is stored in ISO format
        query = f"SELECT id, timestamp FROM clicks WHERE timestamp {operator} ? || 'T00:00:00.000000Z'"
        cursor.execute(query, (date,))
        rows = cursor.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")

    # Format response
    result = [
        ClickResponse(
            id=str(row["id"]),
            timestamp=row["timestamp"]
        )
        for row in rows
    ]
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)