import sqlite3
from fastapi import FastAPI, Response, status
from fastapi.responses import JSONResponse
from datetime import datetime
import os

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS clicks
             (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT)''')

# Commit the changes
conn.commit()

# Close the connection
conn.close()

# Function to get a connection to the database
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Function to get all clicks
def get_all_clicks():
    conn = get_db_connection()
    clicks = conn.execute('SELECT * FROM clicks').fetchall()
    conn.close()
    return clicks

# Function to get clicks based on date and direction
def get_clicks(date, direction):
    conn = get_db_connection()
    if direction == '<':
        clicks = conn.execute('SELECT * FROM clicks WHERE DATE(timestamp) < ?', (date,)).fetchall()
    elif direction == '>':
        clicks = conn.execute('SELECT * FROM clicks WHERE DATE(timestamp) > ?', (date,)).fetchall()
    elif direction == '<=':
        clicks = conn.execute('SELECT * FROM clicks WHERE DATE(timestamp) <= ?', (date,)).fetchall()
    elif direction == '>=':
        clicks = conn.execute('SELECT * FROM clicks WHERE DATE(timestamp) >= ?', (date,)).fetchall()
    conn.close()
    return clicks

# POST endpoint to register a click
@app.post("/click", status_code=201)
async def register_click():
    conn = get_db_connection()
    timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute('INSERT INTO clicks (timestamp) VALUES (?)', (timestamp,))
    conn.commit()
    conn.close()
    return Response(status_code=201)

# GET endpoint to retrieve clicks based on date and direction
@app.get("/clicks")
async def retrieve_clicks(date: str, direction: str):
    clicks = get_clicks(date, direction)
    if not clicks:
        return JSONResponse(status_code=404, content={"error": "No clicks found"})
    click_list = []
    for click in clicks:
        click_list.append({"id": click['id'], "timestamp": click['timestamp']})
    return JSONResponse(status_code=200, content=click_list)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)