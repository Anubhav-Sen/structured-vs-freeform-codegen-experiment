from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
from datetime import datetime

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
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

class Edit(BaseModel):
    entry_id: int
    content: str
    modifiedBy: str
    summary: str
    modifiedAt: str

# Create entries table
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                lastModifiedBy TEXT NOT NULL,
                lastModifiedAt TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS edits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                modifiedBy TEXT NOT NULL,
                summary TEXT NOT NULL,
                modifiedAt TEXT NOT NULL,
                FOREIGN KEY (entry_id) REFERENCES entries (id)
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
    created_at = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt)
            VALUES (?, ?, ?, ?)
        ''', (entry.title, entry.content, entry.createdBy, created_at))
        entry_id = cursor.lastrowid
    return Entry(id=entry_id, title=entry.title, content=entry.content, lastModifiedBy=entry.createdBy, lastModifiedAt=created_at)

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: str = Path(...)):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>{entry['title']}</h1><p>{entry['content']}</p><p>Last modified by: {entry['lastModifiedBy']} at {entry['lastModifiedAt']}</p>"
    return HTMLResponse(content=html_content)

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: str = Path(...), entry_update: EntryUpdate):
    modified_at = datetime.now().isoformat()
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        conn.execute('''
            UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ?
            WHERE id = ?
        ''', (entry_update.content, entry_update.modifiedBy, modified_at, entryId))
        conn.execute('''
            INSERT INTO edits (entry_id, content, modifiedBy, summary, modifiedAt)
            VALUES (?, ?, ?, ?, ?)
        ''', (entryId, entry_update.content, entry_update.modifiedBy, entry_update.summary, modified_at))
    return Entry(id=entry['id'], title=entry['title'], content=entry_update.content, lastModifiedBy=entry_update.modifiedBy, lastModifiedAt=modified_at)

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_entry_edits(entryId: str = Path(...)):
    with get_db_connection() as conn:
        edits = conn.execute('SELECT * FROM edits WHERE entry_id = ?', (entryId,)).fetchall()
    if edits is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = "<h1>Edit History</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit["summary"]} by {edit["modifiedBy"]} at {edit["modifiedAt"]}: <pre>{edit["content"]}</pre></li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)