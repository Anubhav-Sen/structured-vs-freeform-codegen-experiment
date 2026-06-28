import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import uvicorn
import os

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS clicks
             (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT)''')
conn.commit()

class Click(BaseModel):
    id: int
    timestamp: str

# Endpoint to register a click
@app.post("/click", status_code=201)
def register_click():
    c.execute("INSERT INTO clicks (timestamp) VALUES (?)", (datetime.now().isoformat(),))
    conn.commit()
    return {"message": "Click registered successfully"}

# Endpoint to retrieve clicks
@app.get("/clicks", response_model=list[Click])
def retrieve_clicks(date: str, direction: str):
    try:
        date_obj = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")

    if direction not in ["<", ">", "<=", ">="]:
        raise HTTPException(status_code=400, detail="Invalid direction")

    query = "SELECT * FROM clicks WHERE timestamp "
    if direction == "<":
        query += "< ?"
    elif direction == ">":
        query += "> ?"
    elif direction == "<=":
        query += "<= ?"
    elif direction == ">=":
        query += ">= ?"

    c.execute(query, (date_obj.isoformat() + "T00:00:00",))
    rows = c.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="No clicks found")

    clicks = []
    for row in rows:
        clicks.append(Click(id=row[0], timestamp=row[1]))

    return clicks

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)