import sqlite3
import os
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
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                username TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

# Pydantic model for POST request
class Message(BaseModel):
    content: str
    username: str

# HTML template for messages
HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head><title>MyForum</title></head>
<body>
<h1>MyForum</h1>
<form method="post">
    <input type="text" name="username" placeholder="Your name" required />
    <textarea name="content" placeholder="Your message" required></textarea>
    <button type="submit">Post Message</button>
</form>
<h2>Messages</h2>
<ul>
{% for msg in messages %}
    <li><strong>{{ msg['username'] }}</strong> ({{ msg['created_at'] }}): {{ msg['content'] }}</li>
{% endfor %}
</ul>
</body>
</html>"""

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/messages", response_class=HTMLResponse)
def get_messages(
    limit: Optional[int] = Query(None),
    offset: Optional[int] = Query(None),
    sort: Optional[str] = Query("DESC")
):
    # Validate sort parameter
    if sort not in ["ASC", "DESC"]:
        sort = "DESC"
    
    order = "ASC" if sort == "ASC" else "DESC"
    
    query = f"SELECT content, username, created_at FROM messages ORDER BY created_at {order}"
    params = []
    
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
        if offset is not None:
            query += " OFFSET ?"
            params.append(offset)
    elif offset is not None:
        query += " LIMIT -1 OFFSET ?"
        params.append(offset)
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        messages = [dict(row) for row in rows]
    
    # Format timestamps
    for msg in messages:
        # Convert timestamp to ISO format string if it's not already
        if isinstance(msg['created_at'], datetime):
            msg['created_at'] = msg['created_at'].isoformat()
        elif isinstance(msg['created_at'], str):
            # Parse and reformat for consistency
            try:
                dt = datetime.fromisoformat(msg['created_at'].replace('Z', '+00:00'))
                msg['created_at'] = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                pass
    
    # Render HTML
    html = HTML_TEMPLATE
    # Simple template rendering (replace {% for %} and {{ }} manually)
    if messages:
        items = ""
        for msg in messages:
            items += f"<li><strong>{msg['username']}</strong> ({msg['created_at']}): {msg['content']}</li>"
        html = html.replace("{% for msg in messages %}", "").replace("{% endfor %}", "").replace("{{ msg['username'] }}</strong> ({{ msg['created_at'] }}): {{ msg['content'] }}</li>", items)
    else:
        html = html.replace("{% for msg in messages %}", "").replace("{% endfor %}", "").replace("<li><strong>{{ msg['username'] }}</strong> ({{ msg['created_at'] }}): {{ msg['content'] }}</li>", "")
    
    return HTMLResponse(content=html)

@app.post("/messages")
def post_message(request: Request, username: str = Form(...), content: str = Form(...)):
    # Validate input
    if not username or not content:
        return HTMLResponse(content="Bad Request", status_code=status.HTTP_400_BAD_REQUEST)
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO messages (content, username) VALUES (?, ?)",
            (content, username)
        )
        conn.commit()
    
    # Redirect to GET /messages
    return HTMLResponse(content="Message posted successfully", status_code=status.HTTP_200_OK)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)