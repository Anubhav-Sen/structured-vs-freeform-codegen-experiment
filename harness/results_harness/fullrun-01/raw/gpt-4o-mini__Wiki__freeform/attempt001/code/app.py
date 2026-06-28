from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
from datetime import datetime

app = FastAPI()

DATABASE = 'db.sqlite3'

# Database setup
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                createdBy TEXT NOT NULL,
                lastModifiedBy TEXT,
                lastModifiedAt TEXT
            )
        ''')
        cursor.execute('''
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

@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, title FROM entries")
        entries = cursor.fetchall()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry[0]}">{entry[1]}</a></li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(entry: EntryCreate):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO entries (title, content, createdBy, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)",
                       (entry.title, entry.content, entry.createdBy, entry.createdBy, datetime.now().isoformat()))
        entry_id = cursor.lastrowid
        conn.commit()
    return Entry(id=entry_id, title=entry.title, content=entry.content, lastModifiedBy=entry.createdBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
        entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>{entry[1]}</h1><p>{entry[2]}</p><p>Last modified by: {entry[4]} at {entry[5]}</p>"
    return HTMLResponse(content=html_content)

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: str, entry_update: EntryUpdate):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
        entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?",
                       (entry_update.content, entry_update.modifiedBy, datetime.now().isoformat(), entryId))
        conn.commit()
    
    return Entry(id=entry[0], title=entry[1], content=entry_update.content, lastModifiedBy=entry_update.modifiedBy, lastModifiedAt=datetime.now().isoformat())

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_entry_edits(entryId: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM edits WHERE entryId = ?", (entryId,))
        edits = cursor.fetchall()
    if not edits:
        raise HTTPException(status_code=404, detail="Entry not found or no edits available")
    
    html_content = "<h1>Edit History</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit[5]} by {edit[4]}: {edit[2]} (Summary: {edit[3]})</li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)