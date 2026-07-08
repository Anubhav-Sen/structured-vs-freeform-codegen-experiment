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
    limit: int = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    sort: str = Query(None, regex="^(ASC|DESC)$")
):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        order_by = "created_at ASC" if sort == "ASC" else "created_at DESC" if sort == "DESC" else "created_at"
        query = f"SELECT content, username FROM messages ORDER BY {order_by} LIMIT ? OFFSET ?"
        cursor.execute(query, (limit if limit else 100, offset))
        messages = cursor.fetchall()
    
    # Generate HTML response
    html_content = "<html><body><h1>Messages</h1><ul>"
    for content, username in messages:
        html_content += f"<li><strong>{username}:</strong> {content}</li>"
    html_content += "</ul></body></html>"
    
    return HTMLResponse(content=html_content)

# Endpoint to post a new message
@app.post("/messages", status_code=200)
async def post_message(message: Message):
    if not message.content or not message.username:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
        conn.commit()
    
    return {"message": "Message posted successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)