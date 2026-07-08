import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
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
        title TEXT,
        content TEXT,
        lastModifiedBy TEXT,
        lastModifiedAt TEXT
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entryId TEXT,
        content TEXT,
        modifiedBy TEXT,
        summary TEXT,
        modifiedAt TEXT,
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

# Define the routes
@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    cursor.execute('SELECT title, id FROM entries')
    entries = cursor.fetchall()
    html = '<html><body>'
    for entry in entries:
        html += f'<a href="/entries/{entry[1]}">{entry[0]}</a><br>'
    html += '</body></html>'
    return html

@app.post("/entries", status_code=201)
async def create_entry(new_entry: NewEntry):
    entry_id = str(datetime.now().timestamp())
    cursor.execute('INSERT INTO entries (id, title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, datetime.now().isoformat()))
    cursor.execute('INSERT INTO edits (entryId, content, modifiedBy, summary, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, new_entry.content, new_entry.createdBy, 'Initial creation', datetime.now().isoformat()))
    conn.commit()
    return {'id': entry_id}

@app.get("/entries/{entry_id}", response_class=HTMLResponse)
async def get_entry(entry_id: str):
    cursor.execute('SELECT content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entry_id,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    cursor.execute('SELECT modifiedBy, summary FROM edits WHERE entryId = ? ORDER BY modifiedAt DESC', (entry_id,))
    edits = cursor.fetchall()
    html = f'<html><body><h1>{entry_id}</h1><p>{entry[0]}</p><p>Last modified by {entry[1]} at {entry[2]}</p><h2>Contributors:</h2><ul>'
    for edit in edits:
        html += f'<li>{edit[0]} - {edit[1]}</li>'
    html += '</ul></body></html>'
    return html

@app.put("/entries/{entry_id}")
async def update_entry(entry_id: str, update_entry: UpdateEntry):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entry_id,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (update_entry.content, update_entry.modifiedBy, datetime.now().isoformat(), entry_id))
    cursor.execute('INSERT INTO edits (entryId, content, modifiedBy, summary, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry_id, update_entry.content, update_entry.modifiedBy, update_entry.summary, datetime.now().isoformat()))
    conn.commit()
    return {'id': entry_id}

@app.get("/entries/{entry_id}/edits", response_class=HTMLResponse)
async def get_edits(entry_id: str):
    cursor.execute('SELECT * FROM edits WHERE entryId = ? ORDER BY modifiedAt DESC', (entry_id,))
    edits = cursor.fetchall()
    if edits is None or len(edits) == 0:
        raise HTTPException(status_code=404, detail='Entry not found')
    html = f'<html><body><h1>Edits for {entry_id}</h1><ul>'
    for edit in edits:
        html += f'<li>{edit[3]} - {edit[4]} - {edit[5]}</li>'
    html += '</ul></body></html>'
    return html

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)