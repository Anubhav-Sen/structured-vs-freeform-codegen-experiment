import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS messages
             (content text, username text, submission_time text)''')

conn.commit()
conn.close()

class Message(BaseModel):
    content: str
    username: str

@app.get("/messages")
async def get_messages(limit: Optional[int] = 10, offset: Optional[int] = 0, sort: Optional[str] = "ASC"):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    
    # Validate sort parameter
    if sort.upper() not in ["ASC", "DESC"]:
        raise HTTPException(status_code=400, detail="Invalid sort parameter")
    
    # Get messages from database
    c.execute("SELECT content, username FROM messages ORDER BY submission_time " + sort.upper())
    messages = c.fetchall()
    
    # Apply offset and limit
    messages = messages[offset:offset+limit]
    
    # Create HTML response
    html = "<html><body>"
    for message in messages:
        html += f"<p>{message[0]} - {message[1]}</p>"
    html += "</body></html>"
    
    conn.close()
    return html

@app.post("/messages")
async def post_message(message: Message):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    
    # Insert message into database
    c.execute("INSERT INTO messages VALUES (?, ?, datetime('now'))", (message.content, message.username))
    conn.commit()
    conn.close()
    return {"message": "Message posted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)