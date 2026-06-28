import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from jinja2 import Template

# Initialize FastAPI app
app = FastAPI(title="Wiki API", description="API for a simple wiki where users can add and edit entries, with change tracking.")

# Database initialization
def init_db():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    # Create entries table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS entries (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            last_modified_by TEXT NOT NULL,
            last_modified_at TEXT NOT NULL
        )
    ''')
    # Create edits table for tracking history
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS edits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id TEXT NOT NULL,
            content TEXT NOT NULL,
            modified_by TEXT NOT NULL,
            summary TEXT,
            modified_at TEXT NOT NULL,
            FOREIGN KEY (entry_id) REFERENCES entries (id)
        )
    ''')
    conn.commit()
    conn.close()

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
ENTRIES_LIST_TEMPLATE = """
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
<a href="/entries/new">Create New Entry</a>
</body>
</html>
"""

ENTRY_DETAIL_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>{{ entry.title }}</title></head>
<body>
<h1>{{ entry.title }}</h1>
<div>{{ entry.content|replace('\n', '<br>')|safe }}</div>
<p><em>Last modified at: {{ entry.lastModifiedAt }} by {{ entry.lastModifiedBy }}</em></p>
<a href="/entries/{{ entry.id }}/edits">View Edit History</a> | <a href="/entries/{{ entry.id }}/edit">Edit</a>
<a href="/">Back to List</a>
</body>
</html>
"""

EDIT_HISTORY_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Edit History for {{ title }}</title></head>
<body>
<h1>Edit History for {{ title }}</h1>
<ol>
{% for edit in edits %}
<li>
<strong>{{ edit.modified_at }}</strong> by {{ edit.modified_by }}: {{ edit.summary or "No summary" }}<br>
<blockquote>{{ edit.content|replace('\n', '<br>')|safe }}</blockquote>
</li>
{% endfor %}
</ol>
<a href="/entries/{{ entry_id }}">Back to Entry</a>
</body>
</html>
"""

NEW_ENTRY_FORM_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Create New Entry</title></head>
<body>
<h1>Create New Wiki Entry</h1>
<form method="post">
<label>Title: <input type="text" name="title" required></label><br><br>
<label>Content:<br><textarea name="content" rows="10" cols="60" required></textarea></label><br><br>
<label>Created by: <input type="text" name="createdBy" required></label><br><br>
<input type="submit" value="Create Entry">
</form>
<a href="/">Back to List</a>
</body>
</html>
"""

EDIT_ENTRY_FORM_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Edit Entry</title></head>
<body>
<h1>Edit: {{ title }}</h1>
<form method="post">
<label>Content:<br><textarea name="content" rows="10" cols="60" required>{{ content }}</textarea></label><br><br>
<label>Modified by: <input type="text" name="modifiedBy" required></label><br><br>
<label>Summary: <input type="text" name="summary"></label><br><br>
<input type="submit" value="Update Entry">
</form>
<a href="/entries/{{ entry_id }}">Back to Entry</a>
</body>
</html>
"""

# Helper functions
def get_db():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

def entry_exists(entry_id: str) -> bool:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM entries WHERE id = ?", (entry_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def get_entry(entry_id: str) -> Optional[Entry]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM entries WHERE id = ?", (entry_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return Entry(
            id=row["id"],
            title=row["title"],
            content=row["content"],
            lastModifiedBy=row["last_modified_by"],
            lastModifiedAt=row["last_modified_at"]
        )
    return None

# Routes
@app.get("/entries", response_class=HTMLResponse)
def list_entries():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM entries")
    rows = cursor.fetchall()
    conn.close()
    
    entries = [{"id": row["id"], "title": row["title"]} for row in rows]
    template = Template(ENTRIES_LIST_TEMPLATE)
    return template.render(entries=entries)

@app.get("/entries/new", response_class=HTMLResponse)
def new_entry_form():
    template = Template(NEW_ENTRY_FORM_TEMPLATE)
    return template.render()

@app.post("/entries", response_model=Entry, status_code=201)
def create_entry(request: Request):
    form_data = {}
    async def parse_form():
        body = await request.body()
        body_str = body.decode()
        if body_str:
            for item in body_str.split('&'):
                key, value = item.split('=', 1)
                form_data[key] = value.replace('+', ' ')
    
    # Since we can't use async in normal function, we'll handle form manually
    # FastAPI doesn't allow mixing async and sync easily without extra dependencies
    # So we'll use a workaround for form parsing
    try:
        body = request.scope.get("body", b"")
        if not body:
            # Try to get body from request
            pass
    except:
        pass
    
    # Instead, we'll use Form parameters for the HTML form, but keep JSON for API
    # We need to support both HTML forms and JSON API calls
    try:
        # Try to parse as JSON first
        body_bytes = b""
        async for chunk in request.stream():
            body_bytes += chunk
        if body_bytes:
            try:
                data = json.loads(body_bytes.decode())
                new_entry = NewEntry(**data)
                entry_id = new_entry.title.lower().replace(" ", "-")
                
                # Check if entry with this ID already exists
                if entry_exists(entry_id):
                    # Make it unique
                    entry_id = f"{entry_id}-{datetime.now().timestamp()}"
                
                conn = get_db()
                cursor = conn.cursor()
                created_at = datetime.now().isoformat()
                
                # Insert into entries
                cursor.execute(
                    "INSERT INTO entries (id, title, content, last_modified_by, last_modified_at) VALUES (?, ?, ?, ?, ?)",
                    (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, created_at)
                )
                
                # Insert first edit record
                cursor.execute(
                    "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
                    (entry_id, new_entry.content, new_entry.createdBy, "Initial creation", created_at)
                )
                
                conn.commit()
                conn.close()
                
                return Entry(
                    id=entry_id,
                    title=new_entry.title,
                    content=new_entry.content,
                    lastModifiedBy=new_entry.createdBy,
                    lastModifiedAt=created_at
                )
            except json.JSONDecodeError:
                # If JSON parsing fails, assume form data
                pass
        
        # If we get here, try to parse as form data
        body_str = body_bytes.decode()
        form_data = {}
        if body_str:
            for item in body_str.split('&'):
                if '=' in item:
                    key, value = item.split('=', 1)
                    # URL decode
                    value = value.replace('+', ' ')
                    form_data[key] = value
        
        if not form_data or 'title' not in form_data:
            # Return the form again if no data
            template = Template(NEW_ENTRY_FORM_TEMPLATE)
            return HTMLResponse(template.render())
        
        title = form_data.get('title', '')
        content = form_data.get('content', '')
        created_by = form_data.get('createdBy', '')
        
        if not title or not content or not created_by:
            template = Template(NEW_ENTRY_FORM_TEMPLATE)
            return HTMLResponse(template.render())
        
        entry_id = title.lower().replace(" ", "-")
        if entry_exists(entry_id):
            entry_id = f"{entry_id}-{datetime.now().timestamp()}"
        
        conn = get_db()
        cursor = conn.cursor()
        created_at = datetime.now().isoformat()
        
        cursor.execute(
            "INSERT INTO entries (id, title, content, last_modified_by, last_modified_at) VALUES (?, ?, ?, ?, ?)",
            (entry_id, title, content, created_by, created_at)
        )
        
        cursor.execute(
            "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
            (entry_id, content, created_by, "Initial creation", created_at)
        )
        
        conn.commit()
        conn.close()
        
        # Redirect to the new entry
        return HTMLResponse(f'<html><body>Entry created! <a href="/entries/{entry_id}">View Entry</a></body></html>')
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry_html(entryId: str):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    template = Template(ENTRY_DETAIL_TEMPLATE)
    return template.render(entry=entry)

@app.put("/entries/{entryId}", response_model=Entry)
def update_entry(entryId: str, update_entry_data: UpdateEntry):
    if not entry_exists(entryId):
        raise HTTPException(status_code=404, detail="Entry not found")
    
    conn = get_db()
    cursor = conn.cursor()
    updated_at = datetime.now().isoformat()
    
    # Update the entry
    cursor.execute(
        "UPDATE entries SET content = ?, last_modified_by = ?, last_modified_at = ? WHERE id = ?",
        (update_entry_data.content, update_entry_data.modifiedBy, updated_at, entryId)
    )
    
    # Create edit history record
    cursor.execute(
        "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
        (entryId, update_entry_data.content, update_entry_data.modifiedBy, update_entry_data.summary, updated_at)
    )
    
    conn.commit()
    conn.close()
    
    # Return updated entry
    return Entry(
        id=entryId,
        title=get_entry(entryId).title,
        content=update_entry_data.content,
        lastModifiedBy=update_entry_data.modifiedBy,
        lastModifiedAt=updated_at
    )

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_edit_history(entryId: str):
    if not entry_exists(entryId):
        raise HTTPException(status_code=404, detail="Entry not found")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM edits WHERE entry_id = ? ORDER BY modified_at DESC", 
        (entryId,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    edits = []
    for row in rows:
        edits.append({
            "modified_at": row["modified_at"],
            "modified_by": row["modified_by"],
            "summary": row["summary"],
            "content": row["content"]
        })
    
    # Get the title for display
    entry = get_entry(entryId)
    title = entry.title if entry else "Unknown"
    
    template = Template(EDIT_HISTORY_TEMPLATE)
    return template.render(edits=edits, title=title, entry_id=entryId)

@app.get("/entries/{entryId}/edit", response_class=HTMLResponse)
def edit_entry_form(entryId: str):
    entry = get_entry(entryId)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    template = Template(EDIT_ENTRY_FORM_TEMPLATE)
    return template.render(
        entry_id=entryId,
        title=entry.title,
        content=entry.content
    )

@app.post("/entries/{entryId}/edit")
async def process_edit_entry(entryId: str, request: Request):
    if not entry_exists(entryId):
        raise HTTPException(status_code=404, detail="Entry not found")
    
    form_data = await request.form()
    content = form_data.get('content', '')
    modified_by = form_data.get('modifiedBy', '')
    summary = form_data.get('summary', '')
    
    if not content or not modified_by:
        raise HTTPException(status_code=400, detail="Content and modifiedBy are required")
    
    conn = get_db()
    cursor = conn.cursor()
    updated_at = datetime.now().isoformat()
    
    # Update the entry
    cursor.execute(
        "UPDATE entries SET content = ?, last_modified_by = ?, last_modified_at = ? WHERE id = ?",
        (content, modified_by, updated_at, entryId)
    )
    
    # Create edit history record
    cursor.execute(
        "INSERT INTO edits (entry_id, content, modified_by, summary, modified_at) VALUES (?, ?, ?, ?, ?)",
        (entryId, content, modified_by, summary, updated_at)
    )
    
    conn.commit()
    conn.close()
    
    # Redirect to the entry page
    return HTMLResponse(f'<html><body>Entry updated! <a href="/entries/{entryId}">View Entry</a></body></html>')

# Root redirect
@app.get("/", response_class=HTMLResponse)
def root():
    return HTMLResponse('<html><body><h1>Wiki API</h1><a href="/entries">View Wiki Entries</a></body></html>')

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)