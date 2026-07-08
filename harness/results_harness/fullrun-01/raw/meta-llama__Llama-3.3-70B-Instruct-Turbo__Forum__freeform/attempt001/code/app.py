from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import os
from typing import Optional

# Define the Message schema
class Message(BaseModel):
    content: str
    username: str

# Create the FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the messages table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS messages
    (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, username TEXT, submission_time DATETIME DEFAULT CURRENT_TIMESTAMP)
''')
conn.commit()

# Define the GET endpoint for retrieving messages
@app.get("/messages", response_class=HTMLResponse)
async def get_messages(limit: Optional[int] = None, offset: Optional[int] = None, sort: Optional[str] = None):
    # Validate the sort parameter
    if sort is not None and sort not in ["ASC", "DESC"]:
        raise HTTPException(status_code=400, detail="Invalid sort parameter")

    # Build the SQL query
    query = "SELECT content, username, submission_time FROM messages"
    params = []
    if sort is not None:
        query += " ORDER BY submission_time " + ("ASC" if sort == "ASC" else "DESC")
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    if offset is not None:
        query += " OFFSET ?"
        params.append(offset)

    # Execute the SQL query
    cursor.execute(query, params)
    messages = cursor.fetchall()

    # Build the HTML response
    html = "<html><body><h1>Messages</h1><ul>"
    for message in messages:
        html += f"<li>{message[0]} by {message[1]} at {message[2]}</li>"
    html += "</ul></body></html>"

    return html

# Define the POST endpoint for posting a new message
@app.post("/messages")
async def post_message(message: Message):
    # Validate the message
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid message")

    # Insert the message into the database
    cursor.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
    conn.commit()

    return {"message": "Message posted successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)