from fastapi import FastAPI, HTTPException, Path, Body
from fastapi.responses import HTMLResponse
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

# Create entries table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                createdBy TEXT NOT NULL,
                lastModifiedBy TEXT,
                lastModifiedAt TEXT
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS edits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entryId INTEGER,
                modifiedBy TEXT,
                summary TEXT,
                createdAt TEXT,
                FOREIGN KEY (entryId) REFERENCES entries (id)
            )
        ''')
    conn.close()

init_db()

@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    with get_db_connection() as conn:
        entries = conn.execute('SELECT id, title FROM entries').fetchall()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry["id"]}">{entry["title"]}</a></li>'
    html_content += "</ul>"
    return html_content

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(new_entry: NewEntry):
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO entries (title, content, createdBy, lastModifiedBy, lastModifiedAt)
            VALUES (?, ?, ?, ?, ?)
        ''', (new_entry.title, new_entry.content, new_entry.createdBy, new_entry.createdBy, "2023-01-01T00:00:00"))
        entry_id = cursor.lastrowid
    return Entry(id=str(entry_id), title=new_entry.title, content=new_entry.content, lastModifiedBy=new_entry.createdBy, lastModifiedAt="2023-01-01T00:00:00")

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: str = Path(...)):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>{entry['title']}</h1><p>{entry['content']}</p><p>Created by: {entry['createdBy']}</p>"
    return html_content

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: str = Path(...), update_entry: UpdateEntry = Body(...)):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    with get_db_connection() as conn:
        conn.execute('''
            UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?
        ''', (update_entry.content, update_entry.modifiedBy, "2023-01-01T00:00:00", entryId))
        conn.execute('''
            INSERT INTO edits (entryId, modifiedBy, summary, createdAt) VALUES (?, ?, ?, ?)
        ''', (entryId, update_entry.modifiedBy, update_entry.summary, "2023-01-01T00:00:00"))
    
    return Entry(id=entryId, title=entry['title'], content=update_entry.content, lastModifiedBy=update_entry.modifiedBy, lastModifiedAt="2023-01-01T00:00:00")

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_entry_edits(entryId: str = Path(...)):
    with get_db_connection() as conn:
        edits = conn.execute('SELECT * FROM edits WHERE entryId = ?', (entryId,)).fetchall()
    if not edits:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    html_content = f"<h1>Edit History for Entry {entryId}</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit["modifiedBy"]}: {edit["summary"]}</li>'
    html_content += "</ul>"
    return html_content

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)