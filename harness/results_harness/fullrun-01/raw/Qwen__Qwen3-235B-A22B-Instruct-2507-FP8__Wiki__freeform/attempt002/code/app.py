import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.responses import JSONResponse

# Initialize FastAPI app
app = FastAPI()

# Setup templates
templates = Jinja2Templates(directory="templates")

# Database setup
DB_NAME = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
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

# Helper functions
def get_entry(entry_id: str) -> Optional[dict]:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
    return None

def get_all_entries() -> List[dict]:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, title FROM entries")
        return [dict(row) for row in cursor.fetchall()]

def get_all_edits(entry_id: str) -> List[dict]:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT entry_id, content, modified_by, summary, modified_at
            FROM edits
            WHERE entry_id = ?
            ORDER BY modified_at ASC
        """, (entry_id,))
        return [dict(row) for row in cursor.fetchall()]

def create_entry(entry_id: str, title: str, content: str, created_by: str):
    now = datetime.utcnow().isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO entries (id, title, content, created_by, last_modified_by, last_modified_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (entry_id, title, content, created_by, created_by, now))
        cursor.execute("""
            INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
            VALUES (?, ?, ?, ?, ?)
        """, (entry_id, content, created_by, "Initial commit", now))
        conn.commit()

def update_entry(entry_id: str, content: str, modified_by: str, summary: str):
    now = datetime.utcnow().isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE entries
            SET content = ?, last_modified_by = ?, last_modified_at = ?
            WHERE id = ?
        """, (content, modified_by, now, entry_id))
        cursor.execute("""
            INSERT INTO edits (entry_id, content, modified_by, summary, modified_at)
            VALUES (?, ?, ?, ?, ?)
        """, (entry_id, content, modified_by, summary, now))
        conn.commit()

# Routes
@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/entries", response_class=HTMLResponse)
def list_entries(request: Request):
    entries = get_all_entries()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f'<li><a href="/entries/{entry["id"]}">{entry["title"]}</a></li>'
    html_content += "</ul>"
    return HTMLResponse(content=html_content)

@app.post("/entries", response_model=EntryResponse, status_code=201)
def create_new_entry(entry: EntryCreate):
    entry_id = str(abs(hash(entry.title + entry.createdBy)) % (10 ** 8))
    existing = get_entry(entry_id)
    if existing:
        # Ensure unique ID
        entry_id = str(int(entry_id) + 1)
    create_entry(entry_id, entry.title, entry.content, entry.createdBy)
    new_entry = get_entry(entry_id)
    return EntryResponse(
        id=new_entry["id"],
        title=new_entry["title"],
        content=new_entry["content"],
        lastModifiedBy=new_entry["last_modified_by"],
        lastModifiedAt=new_entry["last_modified_at"]
    )

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry_by_id(entryId: str, request: Request):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    # Get contributors
    edits = get_all_edits(entryId)
    contributors = list(set(edit["modified_by"] for edit in edits))
    
    html_content = f"""
    <h1>{entry['title']}</h1>
    <div>{entry['content']}</div>
    <p><strong>Last modified:</strong> {entry['last_modified_at']}</p>
    <h3>Contributors:</h3>
    <ul>
    """
    for contributor in contributors:
        html_content += f"<li>{contributor}</li>"
    html_content += "</ul>"
    html_content += f'<p><a href="/entries/{entryId}/edits">View edit history</a></p>'
    
    return HTMLResponse(content=html_content)

@app.put("/entries/{entryId}", response_model=EntryResponse)
def update_existing_entry(entryId: str, entry_update: EntryUpdate):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    update_entry(entryId, entry_update.content, entry_update.modifiedBy, entry_update.summary)
    updated_entry = get_entry(entryId)
    
    return EntryResponse(
        id=updated_entry["id"],
        title=updated_entry["title"],
        content=updated_entry["content"],
        lastModifiedBy=updated_entry["last_modified_by"],
        lastModifiedAt=updated_entry["last_modified_at"]
    )

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_entry_edits(entryId: str, request: Request):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    edits = get_all_edits(entryId)
    if not edits:
        return HTMLResponse(content=f"<h1>Edit History for {entry['title']}</h1><p>No edits yet.</p>")
    
    html_content = f"<h1>Edit History for {entry['title']}</h1><ol>"
    
    # Show diffs
    for i, edit in enumerate(edits):
        prev_content = edits[i-1]["content"] if i > 0 else ""
        current_content = edit["content"]
        
        # Simple diff representation
        html_content += f"""
        <li>
            <strong>{edit['modified_by']}</strong> at {edit['modified_at']}:
            <em>{edit['summary']}</em>
            <details>
                <summary>View changes</summary>
                <div><strong>Previous:</strong><br/>{prev_content or '(empty)'}</div>
                <div><strong>Current:</strong><br/>{current_content}</div>
            </details>
        </li>
        """
    
    html_content += "</ol>"
    return HTMLResponse(content=html_content)

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)