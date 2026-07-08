import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Body
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from uuid import uuid4

# Initialize FastAPI app
app = FastAPI(title="Wiki API", description="API for a simple wiki where users can add and edit entries, with change tracking.")

# Setup templates
templates = Jinja2Templates(directory=".")

# Database initialization
def init_db():
    with sqlite3.connect("db.sqlite3") as conn:
        cursor = conn.cursor()
        # Create entries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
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
                summary TEXT,
                modified_at TEXT NOT NULL,
                FOREIGN KEY (entry_id) REFERENCES entries (id)
            )
        """)
        conn.commit()

# Call init_db to ensure tables exist
init_db()

# Pydantic models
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

# Helper to get entry from DB
def get_entry(entry_id: str) -> Optional[dict]:
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
    return None

# Helper to get all entries
def get_all_entries() -> List[dict]:
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, title FROM entries")
        return [dict(row) for row in cursor.fetchall()]

# Helper to get edits for an entry
def get_entry_edits(entry_id: str) -> List[dict]:
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT modified_by, summary, modified_at, content
            FROM edits
            WHERE entry_id = ?
            ORDER BY modified_at DESC
        """, (entry_id,))
        return [dict(row) for row in cursor.fetchall()]

# Routes
@app.get("/entries", response_class=HTMLResponse)
def list_entries():
    entries = get_all_entries()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry["id"]}">{entry["title"]}</a></li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

@app.post("/entries", response_model=Entry, status_code=201)
def create_entry(new_entry: NewEntry = Body(...)):
    entry_id = str(uuid4())
    now = datetime.utcnow().isoformat() + "Z"
    
    with sqlite3.connect("db.sqlite3") as conn:
        cursor = conn.cursor()
        # Insert into entries
        cursor.execute("""
            INSERT INTO entries (id, title, content, last_modified_by, last_modified_at)
            VALUES (?, ?, ?, ?, ?)
        """, (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, now))
        
        # Insert first edit
        cursor.execute("""
            INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
            VALUES (?, ?, ?, ?, ?)
        """, (entry_id, new_entry.content, new_entry.createdBy, "Created entry", now))
        
        conn.commit()
    
    return Entry(
        id=entry_id,
        title=new_entry.title,
        content=new_entry.content,
        lastModifiedBy=new_entry.createdBy,
        lastModifiedAt=now
    )

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry_by_id(entryId: str):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    # Get contributors
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT modified_by FROM edits WHERE entry_id = ?
        """, (entryId,))
        contributors = [row["modified_by"] for row in cursor.fetchall()]
    
    html_content = f"""
    <h1>{entry['title']}</h1>
    <div>{entry['content']}</div>
    <p><strong>Last modified:</strong> {entry['last_modified_at']}</p>
    <p><strong>Contributors:</strong> {', '.join(contributors)}</p>
    <p><a href="/entries/{entryId}/edits">View edit history</a></p>
    """
    return HTMLResponse(content=html_content)

@app.put("/entries/{entryId}", response_model=Entry)
def update_entry(entryId: str, update_entry: UpdateEntry = Body(...)):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    now = datetime.utcnow().isoformat() + "Z"
    
    with sqlite3.connect("db.sqlite3") as conn:
        cursor = conn.cursor()
        # Update entry
        cursor.execute("""
            UPDATE entries
            SET content = ?, last_modified_by = ?, last_modified_at = ?
            WHERE id = ?
        """, (update_entry.content, update_entry.modifiedBy, now, entryId))
        
        # Insert edit record
        cursor.execute("""
            INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
            VALUES (?, ?, ?, ?, ?)
        """, (entryId, update_entry.content, update_entry.modifiedBy, update_entry.summary, now))
        
        conn.commit()
    
    return Entry(
        id=entryId,
        title=entry['title'],
        content=update_entry.content,
        lastModifiedBy=update_entry.modifiedBy,
        lastModifiedAt=now
    )

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_entry_edits_route(entryId: str):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    edits = get_entry_edits(entryId)
    html_content = f"<h1>Edit History for '{entry['title']}'</h1><ul>"
    for edit in edits:
        html_content += f"""
        <li>
            <strong>{edit['modified_by']}</strong> at {edit['modified_at']}:
            <em>{edit['summary'] or 'No summary'}</em><br>
            <pre>{edit['content']}</pre>
        </li>
        """
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)