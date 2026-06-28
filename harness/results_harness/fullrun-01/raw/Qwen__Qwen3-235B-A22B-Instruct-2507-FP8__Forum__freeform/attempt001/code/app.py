import os
import sqlite3
import json
from typing import Optional
from fastapi import FastAPI, Query, Request, Form, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from datetime import datetime

app = FastAPI()

# Database initialization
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

# Initialize database on startup
init_db()

class Message(BaseModel):
    username: str
    content: str

@app.get("/messages", response_class=HTMLResponse)
def get_messages(
    limit: Optional[int] = Query(None),
    offset: Optional[int] = Query(0),
    sort: Optional[str] = Query("DESC")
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
    
    # Add limit and offset if provided
    if limit is not None:
        query += f" LIMIT {limit}"
        if offset is not None:
            query += f" OFFSET {offset}"
    elif offset is not None:
        query += f" OFFSET {offset}"
    
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    
    # Generate HTML response
    html = "<html><head><title>MyForum</title></head><body>"
    html += "<h1>MyForum</h1>"
    html += "<h2>Messages</h2>"
    html += "<div>"
    for row in rows:
        username, content, created_at = row
        html += f"<div style='border-bottom: 1px solid #ccc; margin-bottom: 10px; padding-bottom: 10px;'>"
        html += f"<p><strong>{username}</strong> <em>posted at {created_at}:</em></p>"
        html += f"<p>{content}</p>"
        html += "</div>"
    html += "</div>"
    
    # Add post form
    html += """
    <h2>Post a new message</h2>
    <form method="post" action="/messages">
        <div style="margin-bottom: 10px;">
            <label for="username">Username:</label><br>
            <input type="text" id="username" name="username" required>
        </div>
        <div style="margin-bottom: 10px;">
            <label for="content">Message:</label><br>
            <textarea id="content" name="content" rows="4" cols="50" required></textarea>
        </div>
        <input type="submit" value="Post Message">
    </form>
    </body></html>
    """
    
    return HTMLResponse(content=html, status_code=200)

@app.post("/messages")
def post_message(
    username: str = Form(...),
    content: str = Form(...)
):
    # Validate input
    if not username or not content:
        return HTMLResponse(content="Invalid input", status_code=400)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO messages (username, content) VALUES (?, ?)",
            (username, content)
        )
        conn.commit()
        conn.close()
        
        # Redirect to messages page
        return HTMLResponse(
            content="<html><body><p>Message posted successfully!</p>"
                   "<a href='/messages'>Back to messages</a></body></html>",
            status_code=200
        )
    except Exception:
        conn.close()
        return HTMLResponse(content="Error saving message", status_code=400)

# Alternative JSON endpoint for posting messages as JSON
@app.post("/messages", response_model=Message)
def post_message_json(message: Message):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO messages (username, content) VALUES (?, ?)",
            (message.username, message.content)
        )
        conn.commit()
        conn.close()
        return message
    except Exception:
        conn.close()
        return HTMLResponse(content="Invalid input", status_code=400)

# Handle both form and JSON POST requests
@app.middleware("http")
async def combine_post_requests(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/messages":
        # Check content type to determine how to process
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            # Let the JSON endpoint handle it
            response = await call_next(request)
            return response
        else:
            # Process as form data in the form endpoint
            body = await request.form()
            username = body.get("username")
            content = body.get("content")
            
            if not username or not content:
                return HTMLResponse(content="Invalid input", status_code=400)
            
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            try:
                cursor.execute(
                    "INSERT INTO messages (username, content) VALUES (?, ?)",
                    (username, content)
                )
                conn.commit()
                conn.close()
                
                # Return success response
                return HTMLResponse(
                    content="<html><body><p>Message posted successfully!</p>"
                           "<a href='/messages'>Back to messages</a></body></html>",
                    status_code=200
                )
            except Exception:
                conn.close()
                return HTMLResponse(content="Error saving message", status_code=400)
    
    response = await call_next(request)
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)