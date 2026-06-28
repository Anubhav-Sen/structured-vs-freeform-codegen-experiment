from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
from datetime import datetime

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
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

# Create the database and the entries table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                lastModifiedBy TEXT NOT NULL,
                lastModifiedAt TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

@app.get("/entries", response_model=List[Entry])
async def get_entries():
    with get_db_connection() as conn:
        entries = conn.execute('SELECT * FROM entries').fetchall()
        return [Entry(**entry) for entry in entries]

@app.post("/entries", response_model=Entry, status_code=201)
async def create_entry(new_entry: NewEntry):
    entry_id = str(datetime.now().timestamp())
    last_modified_at = datetime.now().isoformat()
    entry = (entry_id, new_entry.title, new_entry.content, new_entry.createdBy, last_modified_at)
    
    with get_db_connection() as conn:
        conn.execute('INSERT INTO entries (id, title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)', entry)
        conn.commit()
    
    return Entry(id=entry_id, title=new_entry.title, content=new_entry.content, lastModifiedBy=new_entry.createdBy, lastModifiedAt=last_modified_at)

@app.get("/entries/{entryId}", response_model=Entry)
async def get_entry(entryId: str = Path(..., title="The ID of the entry to get")):
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        return Entry(**entry)

@app.put("/entries/{entryId}", response_model=Entry)
async def update_entry(entryId: str, update_entry: UpdateEntry):
    last_modified_at = datetime.now().isoformat()
    
    with get_db_connection() as conn:
        entry = conn.execute('SELECT * FROM entries WHERE id = ?', (entryId,)).fetchone()
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        conn.execute('''
            UPDATE entries 
            SET content = ?, lastModifiedBy = ?, lastModifiedAt = ?
            WHERE id = ?
        ''', (update_entry.content, update_entry.modifiedBy, last_modified_at, entryId))
        conn.commit()
    
    return Entry(id=entryId, title=entry['title'], content=update_entry.content, lastModifiedBy=update_entry.modifiedBy, lastModifiedAt=last_modified_at)

@app.get("/entries/{entryId}/edits")
async def get_entry_edits(entryId: str):
    # Placeholder for edit history, as we don't have a separate edits table
    raise HTTPException(status_code=404, detail="Entry not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)