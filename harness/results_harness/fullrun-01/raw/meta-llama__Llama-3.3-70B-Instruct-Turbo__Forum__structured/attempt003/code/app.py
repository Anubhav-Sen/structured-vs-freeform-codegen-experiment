import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

# Create a new FastAPI application
app = FastAPI()

# Define the Message model
class Message(BaseModel):
    content: str
    username: str

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the messages table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS messages
    (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, username TEXT, submission_time TEXT DEFAULT CURRENT_TIMESTAMP)
''')

# Commit the changes
conn.commit()

# Define the route for getting all messages
@app.get("/messages")
async def get_messages(limit: Optional[int] = None, offset: Optional[int] = None, sort: Optional[str] = None):
    # Convert the sort parameter to uppercase for consistency
    if sort:
        sort = sort.upper()

    # Build the SQL query
    query = "SELECT * FROM messages"
    params = []

    # Apply the offset and limit if provided
    if offset is not None:
        query += " OFFSET ?"
        params.append(offset)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    # Apply the sorting if provided
    if sort:
        if sort == "ASC":
            query += " ORDER BY submission_time ASC"
        elif sort == "DESC":
            query += " ORDER BY submission_time DESC"
        else:
            raise HTTPException(status_code=400, detail="Invalid sort parameter")

    # Execute the query
    cursor.execute(query, params)

    # Fetch all the results
    results = cursor.fetchall()

    # Build the HTML response
    html = "<html><body><h1>Messages</h1><ul>"
    for result in results:
        html += f"<li>{result[1]} - {result[2]}</li>"
    html += "</ul></body></html>"

    # Return the HTML response
    return html

# Define the route for posting a new message
@app.post("/messages")
async def post_message(message: Message):
    # Insert the message into the database
    cursor.execute("INSERT INTO messages (content, username) VALUES (?, ?)", (message.content, message.username))
    conn.commit()

    # Return a 200 response
    return {"message": "Message posted successfully"}

# Start the FastAPI application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)