import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from fastapi.responses import HTMLResponse

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

# Create a Message schema
class Message(BaseModel):
    content: str
    username: str

# Function to initialize the database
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

# Initialize the database
init_db()

# Endpoint to retrieve messages
@app.get("/messages", response_class=HTMLResponse)
async def get_messages(
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
    sort: str = Query("ASC", regex="^(ASC|DESC)$")
):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        order = "ASC" if sort == "ASC" else "DESC"
        cursor.execute(f'''
            SELECT content, username, created_at FROM messages
            ORDER BY created_at {order}
            LIMIT ? OFFSET ?
        ''', (limit, offset))
        messages = cursor.fetchall()

    # Format messages as HTML
    response_html = "<h1>Messages</h1><ul>"
    for content, username, created_at in messages:
        response_html += f"<li><strong>{username}</strong>: {content} <em>({created_at})</em></li>"
    response_html += "</ul>"
    
    return response_html

# Endpoint to post a new message
@app.post("/messages")
async def post_message(message: Message):
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO messages (content, username) VALUES (?, ?)
        ''', (message.content, message.username))
        conn.commit()
    
    return {"status": "success"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)