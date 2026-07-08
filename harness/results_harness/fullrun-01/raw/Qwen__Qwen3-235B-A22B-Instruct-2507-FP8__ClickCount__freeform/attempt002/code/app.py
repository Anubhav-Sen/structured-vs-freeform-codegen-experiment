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

# Pydantic model for request body
class ClickCreate(BaseModel):
    id: str
    timestamp: str

# Helper to validate and parse timestamp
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
    if not click.id or not click.timestamp or not validate_timestamp(click.timestamp):
        raise HTTPException(status_code=400, detail="Invalid click data")
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO clicks (id, timestamp) VALUES (?, ?)",
                (click.id, click.timestamp)
            )
            conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Click ID already exists")
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to register click")
    
    return

@app.get("/clicks", status_code=200)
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
    
    # Map direction to SQL operator
    op_map = {
        "<": "<",
        ">": ">",
        "<=": "<=",
        ">=": ">="
    }
    operator = op_map[direction]
    
    query = f"SELECT id, timestamp FROM clicks WHERE datetime(timestamp) {operator} datetime(?)"
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, (date,))
        rows = cursor.fetchall()
    
    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    result = [
        {"id": row["id"], "timestamp": row["timestamp"]} for row in rows
    ]
    
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)