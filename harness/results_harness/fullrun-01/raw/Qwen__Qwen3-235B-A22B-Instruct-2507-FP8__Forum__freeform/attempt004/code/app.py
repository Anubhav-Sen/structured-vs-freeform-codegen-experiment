import os
import sqlite3
import html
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
def startup_event():
    init_db()

class Message(BaseModel):
    content: str
    username: str

@app.get("/messages", response_class=HTMLResponse)
def get_messages(
    limit: Optional[str] = None,
    offset: Optional[str] = None,
    sort: Optional[str] = None
):
    # Parse query parameters with defaults
    try:
        limit_val = int(limit) if limit is not None else 10
    except ValueError:
        limit_val = 10

    try:
        offset_val = int(offset) if offset is not None else 0
    except ValueError:
        offset_val = 0

    # Determine sort order
    if sort and sort.upper() == "ASC":
        order = "ASC"
    else:
        order = "DESC"  # default to DESC (newer first)

    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute(
        '''
        SELECT content, username, created_at FROM messages
        ORDER BY created_at {}
        LIMIT ? OFFSET ?
        '''.format(order),
        (limit_val, offset_val)
    )
    rows = cursor.fetchall()
    conn.close()

    # Generate HTML response
    html_content = "<html><body><h1>MyForum</h1><ul>"
    for content, username, created_at in rows:
        html_content += f"<li><strong>{html.escape(username)}:</strong> {html.escape(content)} <em>({created_at})</em></li>"
    html_content += "</ul></body></html>"

    return HTMLResponse(content=html_content, status_code=200)

@app.post("/messages", status_code=200)
def post_message(message: Message):
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO messages (content, username) VALUES (?, ?)',
        (message.content, message.username)
    )
    conn.commit()
    conn.close()
    return {"status": "Message posted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)