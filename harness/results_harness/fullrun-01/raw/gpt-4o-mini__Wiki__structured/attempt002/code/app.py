from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import List, Optional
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
                last_modified_by TEXT NOT NULL,
                last_modified_at TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS edits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id INTEGER,
                modified_by TEXT NOT NULL,
                summary TEXT NOT NULL,
                modified_at TEXT NOT NULL,
                FOREIGN KEY (entry_id) REFERENCES entries (id)
            )
        ''')
        conn.commit()

init_db()

# Pydantic models
class Entry(BaseModel):
    id: int
    title: str
    content: str
    last_modified_by: str
    last_modified_at: str

class NewEntry(BaseModel):
    title: str
    content: str
    createdBy: str

class UpdateEntry(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# API Endpoints
@app.get("/entries", response_model=List[Entry])
async def get_entries():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries")
        rows = cursor.fetchall()
        return [Entry(id=row[0], title=row[1], content=row[2], last_modified_by=row[3], last_modified_at=row[4]) for row in rows]

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(new_entry: NewEntry):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        last_modified_at = datetime.now().isoformat()
        cursor.execute("INSERT INTO entries (title, content, last_modified_by, last_modified_at) VALUES (?, ?, ?, ?)",
                       (new_entry.title, new_entry.content, new_entry.createdBy, last_modified_at))
        entry_id = cursor.lastrowid
        conn.commit()
        return Entry(id=entry_id, title=new_entry.title, content=new_entry.content, last_modified_by=new_entry.createdBy, last_modified_at=last_modified_at)

@app.get("/entries/{entryId}", response_model=Entry)
async def get_entry(entryId: int = Path(..., title="The ID of the entry to get")):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        return Entry(id=row[0], title=row[1], content=row[2], last_modified_by=row[3], last_modified_at=row[4])

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: int, update_entry: UpdateEntry):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        last_modified_at = datetime.now().isoformat()
        cursor.execute("UPDATE entries SET content = ?, last_modified_by = ?, last_modified_at = ? WHERE id = ?",
                       (update_entry.content, update_entry.modifiedBy, last_modified_at, entryId))
        cursor.execute("INSERT INTO edits (entry_id, modified_by, summary, modified_at) VALUES (?, ?, ?, ?)",
                       (entryId, update_entry.modifiedBy, update_entry.summary, last_modified_at))
        conn.commit()
        return Entry(id=row[0], title=row[1], content=update_entry.content, last_modified_by=update_entry.modifiedBy, last_modified_at=last_modified_at)

@app.get("/entries/{entryId}/edits")
async def get_entry_edits(entryId: int):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM edits WHERE entry_id = ?", (entryId,))
        rows = cursor.fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail="Entry not found")
        return [{"entry_id": row[1], "modified_by": row[2], "summary": row[3], "modified_at": row[4]} for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)