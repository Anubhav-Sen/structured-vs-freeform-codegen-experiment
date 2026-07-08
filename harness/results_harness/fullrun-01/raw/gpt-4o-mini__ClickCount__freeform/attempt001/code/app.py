from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import sqlite3
import os
from datetime import datetime

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clicks (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

class Click(BaseModel):
    id: str
    timestamp: str

@app.post("/click", status_code=201)
def register_click(click: Click):
    try:
        datetime.fromisoformat(click.timestamp)  # Validate timestamp format
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO format.")

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO clicks (id, timestamp) VALUES (?, ?)', (click.id, click.timestamp))
        conn.commit()
    return {"message": "Click registered successfully."}

@app.get("/clicks", status_code=200)
def get_clicks(date: str, direction: str = Query(..., regex="^(<|>|<=|>=)$")):
    try:
        datetime.fromisoformat(date)  # Validate date format
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format.")

    query = f"SELECT id, timestamp FROM clicks WHERE timestamp {direction} ?"
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (date,))
        rows = cursor.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found.")

    clicks = [{"id": row[0], "timestamp": row[1]} for row in rows]
    return clicks

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)