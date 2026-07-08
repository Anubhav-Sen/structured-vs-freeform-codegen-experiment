import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from fastapi.responses import HTMLResponse

app = FastAPI()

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

class Message(BaseModel):
    content: str
    username: str

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/messages", response_class=HTMLResponse)
async def get_messages(
    limit: int = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    sort: str = Query(None)
):
    sort_order = 'ASC'
    if sort:
        sort_order = 'DESC' if sort.lower() == 'desc' else 'ASC'

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(f'''
            SELECT content, username, created_at FROM messages
            ORDER BY created_at {sort_order}
            LIMIT ? OFFSET ?
        ''', (limit if limit else 100, offset))
        messages = cursor.fetchall()

    response_html = "<html><body><h1>Messages</h1><ul>"
    for content, username, created_at in messages:
        response_html += f"<li><strong>{username}</strong>: {content} <em>({created_at})</em></li>"
    response_html += "</ul></body></html>"
    
    return response_html

@app.post("/messages")
async def post_message(message: Message):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO messages (content, username) VALUES (?, ?)
        ''', (message.content, message.username))
        conn.commit()
    return {"status": "Message posted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)