import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime

app = FastAPI()

# Define the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS entries (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        lastModifiedBy TEXT NOT NULL,
        lastModifiedAt TEXT NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entryId TEXT NOT NULL,
        modifiedBy TEXT NOT NULL,
        summary TEXT NOT NULL,
        content TEXT NOT NULL,
        modifiedAt TEXT NOT NULL,
        FOREIGN KEY (entryId) REFERENCES entries (id)
    )
''')

conn.commit()

# Define the models
class NewEntry(BaseModel):
    title: str
    content: str
    createdBy: str

class UpdateEntry(BaseModel):
    content: str
    modifiedBy: str
    summary: str

class Entry(BaseModel):
    id: str
    title: str
    content: str
    lastModifiedBy: str
    lastModifiedAt: str

# Define the API endpoints
@app.get("/entries")
def get_entries():
    cursor.execute('SELECT id, title FROM entries')
    rows = cursor.fetchall()
    return [f'<a href="/entries/{row[0]}">{row[1]}</a>' for row in rows]

@app.post("/entries")
def create_entry(new_entry: NewEntry):
    entry_id = str(datetime.now().timestamp())
    cursor.execute('INSERT INTO entries (id, title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, datetime.now().isoformat()))
    cursor.execute('INSERT INTO edits (entryId, modifiedBy, summary, content, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, new_entry.createdBy, 'Initial creation', new_entry.content, datetime.now().isoformat()))
    conn.commit()
    return Entry(id=entry_id, title=new_entry.title, content=new_entry.content, lastModifiedBy=new_entry.createdBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entry_id}")
def get_entry(entry_id: str):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entry_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    return f'<h1>{row[1]}</h1><p>{row[2]}</p><p>Last modified by {row[3]} at {row[4]}</p>'

@app.put("/entries/{entry_id}")
def update_entry(entry_id: str, update_entry: UpdateEntry):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entry_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (update_entry.content, update_entry.modifiedBy, datetime.now().isoformat(), entry_id))
    cursor.execute('INSERT INTO edits (entryId, modifiedBy, summary, content, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, update_entry.modifiedBy, update_entry.summary, update_entry.content, datetime.now().isoformat()))
    conn.commit()
    return Entry(id=entry_id, title=row[1], content=update_entry.content, lastModifiedBy=update_entry.modifiedBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entry_id}/edits")
def get_edits(entry_id: str):
    cursor.execute('SELECT * FROM edits WHERE entryId = ?', (entry_id,))
    rows = cursor.fetchall()
    if rows is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    return [f'<p>Modified by {row[2]} at {row[5]}: {row[3]}</p>' for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)