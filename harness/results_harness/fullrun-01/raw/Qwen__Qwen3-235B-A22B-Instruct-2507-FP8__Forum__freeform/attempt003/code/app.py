import sqlite3
import os
from typing import Optional
from fastapi import FastAPI, Request, Form, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

app = FastAPI()

# Database initialization
def init_db():
    conn = sqlite3.connect('db.sqlite3')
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
    conn.close()

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()

class Message(BaseModel):
    content: str
    username: str

@app.get("/messages", response_class=HTMLResponse)
def get_messages(
    request: Request,
    limit: Optional[str] = None,
    offset: Optional[str] = None,
    sort: Optional[str] = None
):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()

    # Build query
    query = "SELECT content, username, created_at FROM messages"
    order_direction = "DESC"  # default
    if sort and sort.upper() == "ASC":
        order_direction = "ASC"
    query += f" ORDER BY created_at {order_direction}"

    # Add LIMIT and OFFSET if provided
    if limit is not None:
        try:
            limit_val = int(limit)
            query += " LIMIT ?"
            if offset is not None:
                try:
                    offset_val = int(offset)
                except ValueError:
                    offset_val = 0
            else:
                offset_val = 0
            cursor.execute(query + " OFFSET ?", (limit_val, offset_val))
        except ValueError:
            cursor.execute(query)
    else:
        cursor.execute(query)

    rows = cursor.fetchall()
    conn.close()

    # Generate HTML response
    html = "<html><body><h1>MyForum</h1><ul>"
    for content, username, created_at in rows:
        html += f"<li><strong>{username}</strong> ({created_at}): {content}</li>"
    html += "</ul></body></html>"
    return HTMLResponse(content=html, status_code=200)

@app.post("/messages", status_code=200)
def post_message(message: Message):
    if not message.content or not message.username:
        return {"error": "Invalid input"}, status.HTTP_400_BAD_REQUEST

    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (content, username) VALUES (?, ?)",
        (message.content, message.username)
    )
    conn.commit()
    conn.close()
    return {"status": "Message posted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)