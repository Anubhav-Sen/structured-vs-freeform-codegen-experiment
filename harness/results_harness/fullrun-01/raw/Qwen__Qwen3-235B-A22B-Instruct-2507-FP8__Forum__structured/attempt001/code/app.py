import os
import sqlite3
import json
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="MyForum", description="MyForum is a simple webapp that allows users to post and read messages.", version="1.0.11")

# Templates directory
templates = Jinja2Templates(directory="templates")

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

# Pydantic model for request body
class Message(BaseModel):
    content: str
    username: str

# Initialize database
init_db()

@app.get("/messages", response_class=HTMLResponse)
def get_messages(
    request: Request,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
    sort: Optional[str] = "DESC"
):
    # Validate sort parameter
    if sort not in ["ASC", "DESC"]:
        sort = "DESC"
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Build query
    query = "SELECT username, content, created_at FROM messages"
    if sort == "ASC":
        query += " ORDER BY created_at ASC"
    else:
        query += " ORDER BY created_at DESC"
    
    if limit is not None:
        query += f" LIMIT {limit}"
        if offset is not None:
            query += f" OFFSET {offset}"
    elif offset is not None:
        query += f" LIMIT -1 OFFSET {offset}"
    
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    
    # Format messages
    messages = []
    for row in rows:
        messages.append({
            "username": row[0],
            "content": row[1],
            "created_at": row[2]
        })
    
    # Generate HTML response
    html_content = """
    <html>
        <head>
            <title>MyForum</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .message { border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; border-radius: 4px; }
                .username { font-weight: bold; color: #0066cc; }
                .content { margin: 5px 0; }
                .time { font-size: 0.8em; color: #666; }
                form { margin-top: 20px; }
                input, textarea, button { margin: 5px; padding: 8px; }
                textarea { width: 100%; height: 100px; }
            </style>
        </head>
        <body>
            <h1>MyForum</h1>
            <div id="messages">
    """
    
    for msg in messages:
        html_content += f"""
                <div class="message">
                    <div class="username">{msg['username']}</div>
                    <div class="content">{msg['content']}</div>
                    <div class="time">{msg['created_at']}</div>
                </div>
        """
    
    html_content += """
            </div>
            <form method="post" action="/messages">
                <h2>Post a new message</h2>
                <input type="text" name="username" placeholder="Your username" required />
                <textarea name="content" placeholder="Your message" required></textarea>
                <button type="submit">Post Message</button>
            </form>
        </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)

@app.post("/messages")
def post_message(message: Message):
    # Validate input
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO messages (username, content) VALUES (?, ?)",
            (message.username, message.content)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Invalid input")
    finally:
        conn.close()
    
    return {"status": "Message posted successfully"}

# Alternative endpoint to handle form submissions from the HTML page
@app.post("/messages", response_class=HTMLResponse)
async def post_message_form(request: Request):
    form = await request.form()
    username = form.get("username")
    content = form.get("content")
    
    if not content or not username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO messages (username, content) VALUES (?, ?)",
            (username, content)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Invalid input")
    finally:
        conn.close()
    
    # Redirect to GET /messages by returning the full page
    return get_messages(request)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)