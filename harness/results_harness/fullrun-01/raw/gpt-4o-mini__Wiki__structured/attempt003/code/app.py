from fastapi import FastAPI, HTTPException, Path, Body
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS middleware for development purposes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

# API Endpoints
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
def create_entry(entry: NewEntry):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, datetime("now"))',
                   (entry.title, entry.content, entry.createdBy))
    conn.commit()
    entry_id = cursor.lastrowid
    conn.close()
    return Entry(id=str(entry_id), title=entry.title, content=entry.content, lastModifiedBy=entry.createdBy, lastModifiedAt="now")

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry(entryId: str = Path(...)):
    conn = get_db_connection()
    entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
    conn.close()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>{entry['title']}</h1><p>{entry['content']}</p><p>Last modified by: {entry['lastModifiedBy']} at {entry['lastModifiedAt']}</p>"
    return html_content

@app.put("/entries/{entryId}", response_model=Entry)
def update_entry(entryId: str = Path(...), entry: UpdateEntry = Body(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = datetime("now") WHERE id = ?',
                   (entry.content, entry.modifiedBy, entryId))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Entry not found")
    conn.commit()
    conn.close()
    return Entry(id=entryId, title="", content=entry.content, lastModifiedBy=entry.modifiedBy, lastModifiedAt="now")

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_entry_edits(entryId: str = Path(...)):
    conn = get_db_connection()
    edits = conn.execute('SELECT * FROM edits WHERE entryId = ?', (entryId,)).fetchall()
    conn.close()
    if not edits:
        raise HTTPException(status_code=404, detail="Entry not found")
    html_content = f"<h1>Edit History for Entry {entryId}</h1><ul>"
    for edit in edits:
        html_content += f'<li>{edit["summary"]} by {edit["modifiedBy"]} at {edit["modifiedAt"]}</li>'
    html_content += "</ul>"
    return html_content

# Create tables if they do not exist
def init_db():
    conn = get_db_connection()
    conn.execute('CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, title TEXT, content TEXT, lastModifiedBy TEXT, lastModifiedAt TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS edits (id INTEGER PRIMARY KEY, entryId INTEGER, modifiedBy TEXT, summary TEXT, modifiedAt TEXT, FOREIGN KEY(entryId) REFERENCES entries(id))')
    conn.close()

if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)