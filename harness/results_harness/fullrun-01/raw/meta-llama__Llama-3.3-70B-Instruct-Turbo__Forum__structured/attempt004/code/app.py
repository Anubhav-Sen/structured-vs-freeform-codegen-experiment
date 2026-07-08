import sqlite3
from fastapi import FastAPI, Request, Response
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
    (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, username TEXT, submission_time DATETIME DEFAULT CURRENT_TIMESTAMP)
''')

# Commit the changes
conn.commit()

# Define the route for getting all messages
@app.get("/messages")
async def get_messages(limit: Optional[int] = 10, offset: Optional[int] = 0, sort: Optional[str] = 'ASC'):
    # Convert the sort parameter to uppercase for consistency
    sort = sort.upper()

    # Check if the sort parameter is valid
    if sort not in ['ASC', 'DESC']:
        sort = 'ASC'

    # Query the database for messages
    cursor.execute('''
        SELECT content, username, submission_time
        FROM messages
        ORDER BY submission_time ''' + ('ASC' if sort == 'ASC' else 'DESC') + '''
        LIMIT ? OFFSET ?
    ''', (limit, offset))

    # Fetch all the messages
    messages = cursor.fetchall()

    # Create the HTML response
    html = '<html><body>'
    for message in messages:
        html += f'<p>Username: {message[1]}<br>Content: {message[0]}<br>Submission Time: {message[2]}</p>'
    html += '</body></html>'

    # Return the HTML response
    return Response(content=html, media_type='text/html')

# Define the route for posting a new message
@app.post("/messages")
async def post_message(message: Message):
    # Insert the message into the database
    cursor.execute('''
        INSERT INTO messages (content, username)
        VALUES (?, ?)
    ''', (message.content, message.username))

    # Commit the changes
    conn.commit()

    # Return a successful response
    return Response(status_code=200)

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)