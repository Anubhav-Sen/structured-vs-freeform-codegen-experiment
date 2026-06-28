from fastapi import FastAPI, HTTPException, Path, Body
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import sqlite3
from typing import List, Optional

app = FastAPI()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models
class Entry(BaseModel):
    id: str
    title: str
    content: str
    lastModifiedBy: str
    lastModifiedAt: str

class NewEntry(BaseModel):
    title: str
    content: str
    createdBy: str

class UpdateEntry(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# Routes
@app.get("/entries", response_class=HTMLResponse)
def get_entries():
    conn = get_db_connection()
    entries = conn.execute('SELECT id, title FROM entries').fetchall()
    conn.close()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry["id"]}">{entry["title"]}</a></li>'
    html_content += "</ul>"
    return html_content

@app.post("/entries", response_model=Entry, status_code=201)
def create_entry(new_entry: NewEntry):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO entries (title, content, createdBy, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (new_entry.title, new_entry.content, new_entry.createdBy, new_entry.createdBy, '2023-01-01T00:00:00'))
    conn.commit()
    entry_id = cursor.lastrowid
    conn.close()
    return Entry(id=str(entry_id), title=new_entry.title, content=new_entry.content, lastModifiedBy=new_entry.createdBy, lastModifiedAt='2023-01-01T00:00:00')

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry(entryId: str = Path(...)):
    conn = get_db_connection()
    entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    conn.close()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>{entry['title']}</h1><p>{entry['content']}</p><p>Created by: {entry['createdBy']}</p>"
    return html_content

@app.put("/entries/{entryId}", response_model=Entry)
def update_entry(entryId: str = Path(...), update_entry: UpdateEntry = Body(...)):
    conn = get_db_connection()
    entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    if entry is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Entry not found")
    
    cursor = conn.cursor()
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (update_entry.content, update_entry.modifiedBy, '2023-01-01T00:00:00', entryId))
    conn.commit()
    conn.close()
    return Entry(id=entryId, title=entry['title'], content=update_entry.content, lastModifiedBy=update_entry.modifiedBy, lastModifiedAt='2023-01-01T00:00:00')

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_entry_edits(entryId: str = Path(...)):
    conn = get_db_connection()
    edits = conn.execute('SELECT modifiedBy, summary FROM edits WHERE entryId = ?', (entryId,)).fetchall()
    conn.close()
    if not edits:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = "<h1>Edit History</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit["modifiedBy"]}: {edit["summary"]}</li>'
    html_content += "</ul>"
    return html_content

# Create the database and the necessary tables
def init_db():
    conn = get_db_connection()
    conn.execute('CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, title TEXT, content TEXT, createdBy TEXT, lastModifiedBy TEXT, lastModifiedAt TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS edits (id INTEGER PRIMARY KEY, entryId INTEGER, modifiedBy TEXT, summary TEXT, FOREIGN KEY(entryId) REFERENCES entries(id))')
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)