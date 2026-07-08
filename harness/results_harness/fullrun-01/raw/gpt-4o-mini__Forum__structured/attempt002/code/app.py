import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional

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
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

# Message model
class Message(BaseModel):
    content: str
    username: str

# Initialize the database
init_db()

@app.get("/messages", response_class=HTMLResponse)
async def get_messages(
    limit: Optional[int] = Query(None, ge=1),
    offset: Optional[int] = Query(0, ge=0),
    sort: Optional[str] = Query(None, enum=["ASC", "DESC"])
):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        order_by = "created_at ASC" if sort == "ASC" else "created_at DESC" if sort == "DESC" else "created_at"
        cursor.execute(f"SELECT username, content FROM messages ORDER BY {order_by} LIMIT ? OFFSET ?", (limit, offset))
        messages = cursor.fetchall()
    
    response_html = "<html><body><h1>Messages</h1><ul>"
    for username, content in messages:
        response_html += f"<li><strong>{username}:</strong> {content}</li>"
    response_html += "</ul></body></html>"
    
    return response_html

@app.post("/messages")
async def post_message(message: Message):
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO messages (username, content) VALUES (?, ?)", (message.username, message.content))
        conn.commit()
    
    return {"detail": "Message posted successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)