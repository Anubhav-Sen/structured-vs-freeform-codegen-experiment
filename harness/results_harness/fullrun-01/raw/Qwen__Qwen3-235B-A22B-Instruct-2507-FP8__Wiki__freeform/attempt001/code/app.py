import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from jinja2 import Template
import os

# Initialize FastAPI app
app = FastAPI()

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create entries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_by TEXT NOT NULL,
                last_modified_by TEXT NOT NULL,
                last_modified_at TEXT NOT NULL
            )
        """)
        # Create edits table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS edits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id TEXT NOT NULL,
                content TEXT NOT NULL,
                modified_by TEXT NOT NULL,
                summary TEXT NOT NULL,
                modified_at TEXT NOT NULL,
                FOREIGN KEY (entry_id) REFERENCES entries (id)
            )
        """)
        conn.commit()

# Models
class EntryCreate(BaseModel):
    title: str
    content: str
    createdBy: str

class EntryUpdate(BaseModel):
    content: str
    modifiedBy: str
    summary: str

class EntryResponse(BaseModel):
    id: str
    title: str
    content: str
    lastModifiedBy: str
    lastModifiedAt: str

class EditResponse(BaseModel):
    entry_id: str
    content: str
    modified_by: str
    summary: str
    modified_at: str

# HTML Templates
ENTRIES_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Wiki Entries</title></head>
<body>
    <h1>Wiki Entries</h1>
    <ul>
    {% for entry in entries %}
        <li><a href="/entries/{{ entry.id }}">{{ entry.title }}</a></li>
    {% endfor %}
    </ul>
    <h2>Create New Entry</h2>
    <form method="post">
        <label>Title: <input type="text" name="title" required></label><br>
        <label>Content: <textarea name="content" required></textarea></label><br>
        <label>Created By: <input type="text" name="createdBy" required></label><br>
        <button type="submit">Create Entry</button>
    </form>
</body>
</html>
"""

ENTRY_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>{{ entry.title }}</title></head>
<body>
    <h1>{{ entry.title }}</h1>
    <div>{{ entry.content }}</div>
    <p><strong>Last Modified:</strong> {{ entry.lastModifiedAt }}</p>
    <h2>Contributors</h2>
    <ul>
    {% for contributor in contributors %}
        <li>{{ contributor }}</li>
    {% endfor %}
    </ul>
    <h2>Edit Entry</h2>
    <form method="post">
        <label>Content: <textarea name="content" required>{{ entry.content }}</textarea></label><br>
        <label>Modified By: <input type="text" name="modifiedBy" required></label><br>
        <label>Summary: <input type="text" name="summary" required></label><br>
        <button type="submit">Update Entry</button>
    </form>
    <p><a href="/entries/{{ entry.id }}/edits">View Edit History</a></p>
    <p><a href="/entries">← Back to Entries</a></p>
</body>
</html>
"""

EDITS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Edit History</title></head>
<body>
    <h1>Edit History for "{{ entry_title }}"</h1>
    <ol reversed>
    {% for edit in edits %}
        <li>
            <p><strong>{{ edit.modified_at }}</strong> by {{ edit.modified_by }}: {{ edit.summary }}</p>
            <pre>{{ edit.content }}</pre>
        </li>
    {% endfor %}
    </ol>
    <p><a href="/entries/{{ entry_id }}">← Back to Entry</a></p>
</body>
</html>
"""

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_entry_by_id(entry_id: str):
    conn = get_db_connection()
    entry = conn.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    conn.close()
    return entry

def get_edits_by_entry_id(entry_id: str):
    conn = get_db_connection()
    edits = conn.execute(
        "SELECT * FROM edits WHERE entry_id = ? ORDER BY modified_at DESC", 
        (entry_id,)
    ).fetchall()
    conn.close()
    return edits

def get_contributors(entry_id: str):
    conn = get_db_connection()
    contributors = conn.execute("""
        SELECT DISTINCT modified_by FROM edits WHERE entry_id = ?
        UNION
        SELECT created_by FROM entries WHERE id = ?
    """, (entry_id, entry_id)).fetchall()
    conn.close()
    return [c['modified_by'] for c in contributors]

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/entries", response_class=HTMLResponse)
def get_entries():
    conn = get_db_connection()
    entries = conn.execute("SELECT id, title FROM entries").fetchall()
    conn.close()
    
    template = Template(ENTRIES_TEMPLATE)
    return template.render(entries=entries)

@app.post("/entries", response_model=EntryResponse, status_code=201)
async def create_entry(request: Request):
    form = await request.form()
    title = form.get("title")
    content = form.get("content")
    created_by = form.get("createdBy")
    
    if not title or not content or not created_by:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    entry_id = str(abs(hash(title + datetime.now().isoformat())))
    
    conn = get_db_connection()
    conn.execute("""
        INSERT INTO entries (id, title, content, created_by, last_modified_by, last_modified_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (entry_id, title, content, created_by, created_by, datetime.now().isoformat()))
    
    # Create initial edit record
    conn.execute("""
        INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
        VALUES (?, ?, ?, ?, ?)
    """, (entry_id, content, created_by, "Created entry", datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    
    return EntryResponse(
        id=entry_id,
        title=title,
        content=content,
        lastModifiedBy=created_by,
        lastModifiedAt=datetime.now().isoformat()
    )

@app.get("/entries/{entry_id}", response_class=HTMLResponse)
def get_entry(entry_id: str):
    entry = get_entry_by_id(entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    contributors = get_contributors(entry_id)
    
    template = Template(ENTRY_TEMPLATE)
    return template.render(entry=dict(entry), contributors=contributors)

@app.put("/entries/{entry_id}", response_model=EntryResponse)
async def update_entry(entry_id: str, request: Request):
    entry = get_entry_by_id(entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    form = await request.form()
    content = form.get("content")
    modified_by = form.get("modifiedBy")
    summary = form.get("summary")
    
    if not content or not modified_by or not summary:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    conn = get_db_connection()
    # Update entry
    conn.execute("""
        UPDATE entries SET content = ?, last_modified_by = ?, last_modified_at = ?
        WHERE id = ?
    """, (content, modified_by, datetime.now().isoformat(), entry_id))
    
    # Create edit record
    conn.execute("""
        INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
        VALUES (?, ?, ?, ?, ?)
    """, (entry_id, content, modified_by, summary, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    
    return EntryResponse(
        id=entry_id,
        title=entry['title'],
        content=content,
        lastModifiedBy=modified_by,
        lastModifiedAt=datetime.now().isoformat()
    )

@app.get("/entries/{entry_id}/edits", response_class=HTMLResponse)
def get_entry_edits(entry_id: str):
    entry = get_entry_by_id(entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    edits = get_edits_by_entry_id(entry_id)
    if not edits:
        edits = []
    
    template = Template(EDITS_TEMPLATE)
    return template.render(
        edits=[dict(edit) for edit in edits], 
        entry_id=entry_id, 
        entry_title=entry['title']
    )

if __name__ == "__main__":
    import uvicorn
    init_db()
    uvicorn.run(app, host="0.0.0.0", port=5000)