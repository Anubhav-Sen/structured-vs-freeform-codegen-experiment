import os
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

# Create the database and messages table if it doesn't exist
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                username TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

# Message schema
class Message(BaseModel):
    content: str
    username: str

# Initialize the database
init_db()

# GET endpoint to retrieve messages
@app.get("/messages", response_class=HTMLResponse)
async def get_messages(limit: Optional[int] = None, offset: Optional[int] = None, sort: Optional[str] = None):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        query = "SELECT content, username, created_at FROM messages"
        
        # Handle sorting
        if sort and sort.lower() in ['asc', 'desc']:
            query += f" ORDER BY created_at {sort.upper()}"
        
        # Handle offset and limit
        if offset is not None:
            query += f" LIMIT -1 OFFSET {offset}"
        if limit is not None:
            query += f" LIMIT {limit}"
        
        cursor.execute(query)
        messages = cursor.fetchall()
        
        # Generate HTML response
        response_html = "<h1>Messages</h1><ul>"
        for content, username, created_at in messages:
            response_html += f"<li><strong>{username}</strong>: {content} <em>({created_at})</em></li>"
        response_html += "</ul>"
        
        return response_html

# POST endpoint to create a new message
@app.post("/messages")
async def post_message(message: Message):
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
        conn.commit()
    
    return {"status": "Message posted successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)