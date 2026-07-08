from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi import Body
from pydantic import BaseModel
import sqlite3
from typing import List
from datetime import datetime
import json

app = FastAPI()

# Define the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS entries
    (id INTEGER PRIMARY KEY, title TEXT, content TEXT, lastModifiedBy TEXT, lastModifiedAt TEXT)
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits
    (id INTEGER PRIMARY KEY, entryId INTEGER, modifiedBy TEXT, summary TEXT, content TEXT, FOREIGN KEY (entryId) REFERENCES entries (id))
''')

# Define the models
class Entry(BaseModel):
    title: str
    content: str
    createdBy: str

class Edit(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# Define the routes
@app.get("/entries", response_class=HTMLResponse)
def get_entries():
    cursor.execute('SELECT id, title FROM entries')
    entries = cursor.fetchall()
    html = '<html><body>'
    for entry in entries:
        html += f'<a href="/entries/{entry[0]}">{entry[1]}</a><br>'
    html += '</body></html>'
    return html

@app.post("/entries", status_code=201)
def create_entry(entry: Entry):
    cursor.execute('INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?)',
                   (entry.title, entry.content, entry.createdBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    cursor.execute('SELECT last_insert_rowid()')
    entry_id = cursor.fetchone()[0]
    return {'id': entry_id, 'title': entry.title, 'content': entry.content, 'lastModifiedBy': entry.createdBy, 'lastModifiedAt': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

@app.get("/entries/{entryId}", response_class=HTMLResponse)
def get_entry(entryId: int):
    cursor.execute('SELECT content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    cursor.execute('SELECT modifiedBy, summary FROM edits WHERE entryId = ?', (entryId,))
    edits = cursor.fetchall()
    html = '<html><body>'
    html += f'Content: {entry[0]}<br>'
    html += f'Last modified by: {entry[1]}<br>'
    html += f'Last modified at: {entry[2]}<br>'
    html += 'Contributors:<br>'
    html += f'Created by: {get_created_by(entryId)}<br>'
    for edit in edits:
        html += f'Modified by: {edit[0]} ({edit[1]})<br>'
    html += '</body></html>'
    return html

def get_created_by(entryId: int):
    cursor.execute('SELECT createdBy FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    return entry[0]

@app.put("/entries/{entryId}")
def update_entry(entryId: int, edit: Edit):
    cursor.execute('SELECT id FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (edit.content, edit.modifiedBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), entryId))
    conn.commit()
    cursor.execute('INSERT INTO edits (entryId, modifiedBy, summary, content) VALUES (?, ?, ?, ?)',
                   (entryId, edit.modifiedBy, edit.summary, edit.content))
    conn.commit()
    cursor.execute('SELECT id, title, content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entryId,))
    updated_entry = cursor.fetchone()
    return {'id': updated_entry[0], 'title': updated_entry[1], 'content': updated_entry[2], 'lastModifiedBy': updated_entry[3], 'lastModifiedAt': updated_entry[4]}

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
def get_edits(entryId: int):
    cursor.execute('SELECT modifiedBy, summary, content FROM edits WHERE entryId = ?', (entryId,))
    edits = cursor.fetchall()
    if edits is None:
        raise HTTPException(status_code=404, detail='Entry not found')
    html = '<html><body>'
    for edit in edits:
        html += f'Modified by: {edit[0]} ({edit[1]})<br>'
        html += f'Content: {edit[2]}<br>'
    html += '</body></html>'
    return html

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)