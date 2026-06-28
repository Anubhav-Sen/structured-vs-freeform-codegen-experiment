import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Allow all origins (you can restrict this in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE = "db.sqlite3"

# Pydantic model for request body
class ClickCreate(BaseModel):
    timestamp: str

# Pydantic model for response
class ClickResponse(BaseModel):
    id: str
    timestamp: str

# Initialize the database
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

# Validate and parse timestamp
def validate_timestamp(ts: str) -> bool:
    try:
        datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/click", status_code=201)
def register_click(click: ClickCreate):
    # Validate timestamp format
    if not validate_timestamp(click.timestamp):
        raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO format.")
    
    click_id = os.urandom(16).hex()
    
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO clicks (id, timestamp) VALUES (?, ?)",
                (click_id, click.timestamp)
            )
            conn.commit()
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to register click")
    
    return {"id": click_id, "timestamp": click.timestamp}

@app.get("/clicks", response_model=List[ClickResponse], status_code=200)
def get_clicks(date: str = Query(...), direction: str = Query(...)):
    # Validate direction
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction. Must be one of '<', '>', '<=', '>='.")
    
    # Validate date format
    try:
        datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
    
    # Build query based on direction
    if direction == "<":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp < ?"
    elif direction == ">":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp > ?"
    elif direction == "<=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp <= ?"
    elif direction == ">=":
        query = "SELECT id, timestamp FROM clicks WHERE timestamp >= ?"
    
    # Append ' 00:00:00' to the date for comparison if it's just a date
    if len(date) == 10:  # YYYY-MM-DD
        compare_date = f"{date} 00:00:00"
    else:
        compare_date = date

    try:
        with sqlite3.connect(DATABASE) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query, (compare_date,))
            rows = cursor.fetchall()
    except Exception:
        raise HTTPException(status_code=400, detail="Error retrieving clicks")
    
    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    return [{"id": row["id"], "timestamp": row["timestamp"]} for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)