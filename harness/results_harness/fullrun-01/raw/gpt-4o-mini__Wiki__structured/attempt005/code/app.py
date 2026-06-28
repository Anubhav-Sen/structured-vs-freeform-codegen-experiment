from fastapi import FastAPI, HTTPException, Path, Body
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
from sqlite3 import Error

app = FastAPI()

DATABASE = 'db.sqlite3'

# Database setup
def create_connection():
    conn = None
    try:
        conn = sqlite3.connect(DATABASE)
        return conn
    except Error as e:
        print(e)
    return conn

def setup_database():
    conn = create_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                createdBy TEXT NOT NULL,
                contributors TEXT NOT NULL DEFAULT ''
            )
        ''')
        conn.commit()
        conn.close()

setup_database()

# Pydantic models
class Entry(BaseModel):
    id: int
    title: str
    content: str
    lastModifiedBy: Optional[str] = None
    lastModifiedAt: Optional[str] = None

class NewEntry(BaseModel):
    title: str
    content: str
    createdBy: str

class UpdateEntry(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# API Endpoints
@app.get("/entries", response_class=FastAPI.responses.HTMLResponse)
async def get_entries():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT title FROM entries")
    entries = cursor.fetchall()
    conn.close()
    html_content = "<h1>Wiki Entries</h1><ul>"
    for entry in entries:
        html_content += f"<li>{entry[0]}</li>"
    html_content += "</ul>"
    return html_content

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(new_entry: NewEntry):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO entries (title, content, createdBy) VALUES (?, ?, ?)",
                   (new_entry.title, new_entry.content, new_entry.createdBy))
    entry_id = cursor.lastrowid
    cursor.execute("UPDATE entries SET contributors = ? WHERE id = ?",
                   (new_entry.createdBy, entry_id))
    conn.commit()
    conn.close()
    return Entry(id=entry_id, title=new_entry.title, content=new_entry.content, lastModifiedBy=new_entry.createdBy)

@app.get("/entries/{entryId}", response_class=FastAPI.responses.HTMLResponse)
async def get_entry(entryId: int = Path(...)):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT title, content, createdBy, contributors FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    conn.close()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    title, content, createdBy, contributors = entry
    contributors_list = createdBy + (", " + contributors if contributors else "")
    html_content = f"<h1>{title}</h1><p>{content}</p><p>Contributors: {contributors_list}</p>"
    return html_content

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: int = Path(...), update_entry: UpdateEntry = Body(...)):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT title, content, createdBy, contributors FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    title, content, createdBy, contributors = entry
    new_contributors = contributors + (", " + update_entry.modifiedBy if contributors else update_entry.modifiedBy)
    cursor.execute("UPDATE entries SET content = ?, contributors = ? WHERE id = ?",
                   (update_entry.content, new_contributors, entryId))
    conn.commit()
    conn.close()
    return Entry(id=entryId, title=title, content=update_entry.content, lastModifiedBy=update_entry.modifiedBy)

@app.get("/entries/{entryId}/edits", response_class=FastAPI.responses.HTMLResponse)
async def get_entry_edits(entryId: int = Path(...)):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT title, content, createdBy, contributors FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    title, content, createdBy, contributors = entry
    contributors_list = createdBy + (", " + contributors if contributors else "")
    html_content = f"<h1>Edit History for {title}</h1><p>Current Content: {content}</p><p>Contributors: {contributors_list}</p>"
    return html_content

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)