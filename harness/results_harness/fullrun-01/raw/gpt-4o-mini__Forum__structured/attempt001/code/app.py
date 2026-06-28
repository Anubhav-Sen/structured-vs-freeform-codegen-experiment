from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import os

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic model for Message
class Message(BaseModel):
    content: str
    username: str

# Create the messages table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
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

@app.get("/messages", response_model=List[Message])
async def get_messages(
    limit: Optional[int] = Query(None, description="The number of messages to return"),
    offset: Optional[int] = Query(None, description="The number of messages to skip before starting to collect the result set"),
    sort: Optional[str] = Query(None, description="The sorting direction of the messages by submission time (older or newer first)")
):
    with get_db_connection() as conn:
        query = "SELECT content, username FROM messages"
        if sort == "ASC":
            query += " ORDER BY created_at ASC"
        elif sort == "DESC":
            query += " ORDER BY created_at DESC"
        
        if offset is not None:
            query += " LIMIT ? OFFSET ?"
            messages = conn.execute(query, (limit, offset)).fetchall()
        else:
            query += " LIMIT ?"
            messages = conn.execute(query, (limit,)).fetchall()

        return [{"content": msg["content"], "username": msg["username"]} for msg in messages]

@app.post("/messages")
async def post_message(message: Message):
    with get_db_connection() as conn:
        try:
            conn.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
            conn.commit()
            return {"status": "success"}
        except Exception as e:
            raise HTTPException(status_code=400, detail="Invalid input")

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)