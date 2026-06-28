import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS messages
             (id INTEGER PRIMARY KEY AUTOINCREMENT, content text, username text, submission_time text)''')

conn.commit()
conn.close()

class Message(BaseModel):
    content: str
    username: str

@app.get("/messages")
async def get_messages(limit: Optional[int] = None, offset: Optional[int] = None, sort: Optional[str] = None):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    query = "SELECT * FROM messages"
    params = []

    if limit is not None or offset is not None:
        query += " LIMIT ? OFFSET ?"
        params = [limit, offset]

    if sort is not None:
        sort = sort.upper()
        if sort not in ["ASC", "DESC"]:
            raise HTTPException(status_code=400, detail="Invalid sort parameter")
        query += " ORDER BY submission_time " + sort

    c.execute(query, params)
    rows = c.fetchall()

    html = "<html><body>"
    for row in rows:
        html += f"<p>{row[1]} - {row[2]}</p>"
    html += "</body></html>"

    conn.close()
    return html

@app.post("/messages")
async def post_message(message: Message):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    c.execute("INSERT INTO messages (content, username, submission_time) VALUES (?, ?, datetime('now'))", (message.content, message.username))
    conn.commit()
    conn.close()
    return {"message": "Message posted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)