import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from jinja2 import Template

# Initialize FastAPI app
app = FastAPI(title="Wiki API", description="API for a simple wiki where users can add and edit entries, with change tracking.")

# Database initialization
def init_db():
    with sqlite3.connect("db.sqlite3") as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                last_modified_by TEXT NOT NULL,
                last_modified_at TEXT NOT NULL
            )
        """)
        conn.execute("""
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

# HTML Templates
ENTRIES_LIST_TEMPLATE = Template("""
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
    <p><a href="/new">Create New Entry</a></p>
</body>
</html>
""")

ENTRY_DETAIL_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head><title>{{ entry.title }}</title></head>
<body>
    <h1>{{ entry.title }}</h1>
    <div>{{ content_html|safe }}</div>
    <p><em>Last modified at: {{ entry.lastModifiedAt }} by {{ entry.lastModifiedBy }}</em></p>
    <p><a href="/entries/{{ entry.id }}/edits">View Edit History</a> | <a href="/edit/{{ entry.id }}">Edit</a></p>
    <p><a href="/">Back to List</a></p>
</body>
</html>
""")

EDITS_LIST_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head><title>Edit History for {{ title }}</title></head>
<body>
    <h1>Edit History for "{{ title }}"</h1>
    <table border="1">
        <tr>
            <th>Date</th>
            <th>Contributor</th>
            <th>Summary</th>
            <th>Changes</th>
        </tr>
        {% for edit in edits %}
        <tr>
            <td>{{ edit.modified_at }}</td>
            <td>{{ edit.modified_by }}</td>
            <td>{{ edit.summary or "No summary" }}</td>
            <td>
                <pre>{{ edit.diff }}</pre>
            </td>
        </tr>
        {% endfor %}
    </table>
    <p><a href="/entries/{{ entry_id }}">Back to Entry</a></p>
</body>
</html>
""")

# Helper to compute diff (simplified line-based diff)
def compute_diff(old: str, new: str) -> str:
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    diff = []
    max_len = max(len(old_lines), len(new_lines))
    for i in range(max_len):
        old_line = old_lines[i] if i < len(old_lines) else ""
        new_line = new_lines[i] if i < len(new_lines) else ""
        if old_line != new_line:
            if old_line:
                diff.append(f"- {old_line}")
            if new_line:
                diff.append(f"+ {new_line}")
        else:
            diff.append(f"  {old_line}")
    return "\n".join(diff)

# Routes
@app.get("/entries", response_class=HTMLResponse)
def list_entries():
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT id, title FROM entries ORDER BY title")
        entries = [dict(row) for row in cursor.fetchall()]
    return ENTRIES_LIST_TEMPLATE.render(entries=entries)

@app.post("/entries", status_code=201, response_model=Entry)
def create_entry(new_entry: NewEntry):
    entry_id = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    now = datetime.utcnow().isoformat() + "Z"
    
    with sqlite3.connect("db.sqlite3") as conn:
        conn.execute(
            "INSERT INTO entries (id, title, content, last_modified_by, last_modified_at) VALUES (?, ?, ?, ?, ?)",
            (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, now)
        )
        conn.execute(
            "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
            (entry_id, new_entry.content, new_entry.createdBy, "Created entry", now)
        )
        conn.commit()
    
    return Entry(
        id=entry_id,
        title=new_entry.title,
        content=new_entry.content,
        lastModifiedBy=new_entry.createdBy,
        lastModifiedAt=now
    )

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry(entryId: str):
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM entries WHERE id = ?", (entryId,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        entry = dict(row)
        # Convert markdown-like content to HTML (very basic)
        content_html = entry["content"].replace("\n", "<br>")
        
        return ENTRY_DETAIL_TEMPLATE.render(
            entry=entry,
            content_html=content_html
        )

@app.put("/entries/{entryId}", response_model=Entry)
def update_entry(entryId: str, update: UpdateEntry):
    now = datetime.utcnow().isoformat() + "Z"
    
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        current = conn.execute("SELECT * FROM entries WHERE id = ?", (entryId,)).fetchone()
        if not current:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        # Compute diff
        diff = compute_diff(current["content"], update.content)
        
        # Update entry
        conn.execute(
            "UPDATE entries SET content = ?, last_modified_by = ?, last_modified_at = ? WHERE id = ?",
            (update.content, update.modifiedBy, now, entryId)
        )
        # Save edit history
        conn.execute(
            "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
            (entryId, update.content, update.modifiedBy, update.summary, now)
        )
        conn.commit()
    
    return Entry(
        id=entryId,
        title=current["title"],
        content=update.content,
        lastModifiedBy=update.modifiedBy,
        lastModifiedAt=now
    )

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_edits(entryId: str):
    with sqlite3.connect("db.sqlite3") as conn:
        conn.row_factory = sqlite3.Row
        # Check if entry exists
        entry = conn.execute("SELECT title FROM entries WHERE id = ?", (entryId,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        edits = conn.execute("""
            SELECT modified_by, summary, modified_at, content
            FROM edits
            WHERE entry_id = ?
            ORDER BY modified_at DESC
        """, (entryId,)).fetchall()
        
        # Build list with diffs
        edit_list = []
        previous_content = ""
        for i, edit in enumerate(reversed(edits)):
            edit_dict = dict(edit)
            if i == 0:
                # First edit (oldest) has no previous
                diff = compute_diff("", edit_dict["content"])
            else:
                diff = compute_diff(previous_content, edit_dict["content"])
            previous_content = edit_dict["content"]
            edit_list.append({
                "modified_by": edit_dict["modified_by"],
                "summary": edit_dict["summary"],
                "modified_at": edit_dict["modified_at"],
                "diff": diff
            })
        
        # Reverse back to newest first
        edit_list.reverse()
        
        return EDITS_LIST_TEMPLATE.render(
            title=entry["title"],
            entry_id=entryId,
            edits=edit_list
        )

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)