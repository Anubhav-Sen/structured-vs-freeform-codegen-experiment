import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

# Create a SQLite database and table if it doesn't exist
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

# Model for Click
class Click(BaseModel):
    id: int
    timestamp: str

# Initialize the database
init_db()

@app.post("/click", status_code=201)
async def register_click():
    timestamp = datetime.utcnow().isoformat()
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO clicks (timestamp) VALUES (?)', (timestamp,))
        conn.commit()
    return {"message": "Click registered successfully"}

@app.get("/clicks", response_model=list[Click])
async def retrieve_clicks(date: str, direction: str):
    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction parameter")
    
    query = f"SELECT id, timestamp FROM clicks WHERE timestamp {direction} ?"
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (date,))
        rows = cursor.fetchall()
    
    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")
    
    clicks = [{"id": row[0], "timestamp": row[1]} for row in rows]
    return clicks

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)