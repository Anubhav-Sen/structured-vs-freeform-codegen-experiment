from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import sqlite3
from datetime import datetime

app = FastAPI()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Models
class EntryCreate(BaseModel):
    title: str
    content: str
    createdBy: str

class EntryUpdate(BaseModel):
    content: str
    modifiedBy: str
    summary: str

class Entry(BaseModel):
    id: int
    title: str
    content: str
    lastModifiedBy: str
    lastModifiedAt: str

# Create entries table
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
                entryId INTEGER NOT NULL,
                content TEXT NOT NULL,
                modifiedBy TEXT NOT NULL,
                summary TEXT NOT NULL,
                modifiedAt TEXT NOT NULL,
                FOREIGN KEY (entryId) REFERENCES entries (id)
            )
        ''')
    conn.commit()

init_db()

@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    with get_db_connection() as conn:
        entries = conn.execute('SELECT id, title FROM entries').fetchall()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry["id"]}">{entry["title"]}</a></li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(entry: EntryCreate):
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO entries (title, content, createdBy, lastModifiedBy, lastModifiedAt)
            VALUES (?, ?, ?, ?, ?)
        ''', (entry.title, entry.content, entry.createdBy, entry.createdBy, datetime.now().isoformat()))
        entry_id = cursor.lastrowid
    return Entry(id=entry_id, title=entry.title, content=entry.content, lastModifiedBy=entry.createdBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: str):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        contributors = [entry["createdBy"]]
        html_content = f"<h1>{entry['title']}</h1><p>{entry['content']}</p><p>Last modified by: {entry['lastModifiedBy']} on {entry['lastModifiedAt']}</p><p>Contributors: {', '.join(contributors)}</p>"
    return HTMLResponse(content=html_content)

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: str, entry_update: EntryUpdate):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        conn.execute('''
            UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?
        ''', (entry_update.content, entry_update.modifiedBy, datetime.now().isoformat(), entryId))
        conn.execute('''
            INSERT INTO edits (entryId, content, modifiedBy, summary, modifiedAt)
            VALUES (?, ?, ?, ?, ?)
        ''', (entryId, entry_update.content, entry_update.modifiedBy, entry_update.summary, datetime.now().isoformat()))
    return Entry(id=entry['id'], title=entry['title'], content=entry_update.content, lastModifiedBy=entry_update.modifiedBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_entry_edits(entryId: str):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        edits = conn.execute('SELECT * FROM edits WHERE entryId = ?', (entryId,)).fetchall()
    html_content = f"<h1>Edit History for {entry['title']}</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit["modifiedBy"]} edited: {edit["summary"]} on {edit["modifiedAt"]}</li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)