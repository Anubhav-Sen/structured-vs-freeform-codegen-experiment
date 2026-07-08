import os
import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

# Create a Click model
class Click(BaseModel):
    id: str
    timestamp: str

# Function to initialize the database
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

# Call the function to initialize the database
init_db()

# Endpoint to register a click
@app.post("/click", status_code=201)
async def register_click(click: Click):
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO clicks (id, timestamp) VALUES (?, ?)', (click.id, click.timestamp))
            conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Click with this ID already exists.")
    return {"message": "Click registered successfully"}

# Endpoint to retrieve clicks
@app.get("/clicks", response_model=List[Click])
async def retrieve_clicks(date: str = Query(...), direction: str = Query(...)):
    valid_directions = ["<", ">", "<=", ">="]
    if direction not in valid_directions:
        raise HTTPException(status_code=400, detail="Invalid direction parameter.")

    query = f"SELECT id, timestamp FROM clicks WHERE timestamp {direction} ?"
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (date,))
        rows = cursor.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found.")

    clicks = [Click(id=row[0], timestamp=row[1]) for row in rows]
    return clicks

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)