import os
import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "default_secret")

# Initialize FastAPI app
app = FastAPI()

# Database setup
DATABASE = "db.sqlite3"

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

class Click(BaseModel):
    timestamp: str

@app.post("/click", status_code=201)
async def register_click(click: Click):
    try:
        timestamp = datetime.fromisoformat(click.timestamp)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO format.")

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO clicks (timestamp) VALUES (?)", (click.timestamp,))
        conn.commit()

    return {"message": "Click registered successfully."}

@app.get("/clicks", response_model=List[Click], status_code=200)
async def get_clicks(date: str = Query(...), direction: str = Query(...)):
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction. Must be one of '<', '>', '<=', '>='.")

    try:
        filter_date = datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format.")

    query = f"SELECT timestamp FROM clicks WHERE timestamp {direction} ?"
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (date,))
        rows = cursor.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found.")

    clicks = [{"id": str(i + 1), "timestamp": row[0]} for i, row in enumerate(rows)]
    return clicks

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)