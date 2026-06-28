import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

# Define the Message model
class Message(BaseModel):
    content: str
    username: str

# Create the FastAPI app
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the messages table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        username TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
''')
conn.commit()

# Define the route to get all messages
@app.get("/messages")
async def get_messages(limit: Optional[int] = None, offset: Optional[int] = None, sort: Optional[str] = None):
    query = "SELECT * FROM messages"
    params = []
    
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
        
    if offset is not None:
        query += " OFFSET ?"
        params.append(offset)
        
    if sort is not None:
        if sort.upper() == "ASC":
            query += " ORDER BY created_at ASC"
        elif sort.upper() == "DESC":
            query += " ORDER BY created_at DESC"
        else:
            raise HTTPException(status_code=400, detail="Invalid sort parameter")
    
    cursor.execute(query, params)
    messages = cursor.fetchall()
    
    # Convert the messages to a list of dictionaries
    messages = [{"id": message[0], "content": message[1], "username": message[2], "created_at": message[3]} for message in messages]
    
    return messages

# Define the route to post a new message
@app.post("/messages")
async def post_message(message: Message):
    cursor.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
    conn.commit()
    
    return {"message": "Message posted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)