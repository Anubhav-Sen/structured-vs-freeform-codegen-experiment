from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi import Body
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3
import json
from jinja2 import Template

app = FastAPI()

# Define the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the tables if they do not exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        lastModifiedBy TEXT NOT NULL,
        lastModifiedAt TEXT NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entryId INTEGER NOT NULL,
        content TEXT NOT NULL,
        modifiedBy TEXT NOT NULL,
        summary TEXT NOT NULL,
        modifiedAt TEXT NOT NULL,
        FOREIGN KEY (entryId) REFERENCES entries (id)
    )
''')

# Commit the changes
conn.commit()

# Define the models
class Entry(BaseModel):
    title: str
    content: str
    createdBy: str

class EditEntry(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# Define the templates
template_entries = Template('''
    <html>
        <body>
            <h1>Entries</h1>
            <ul>
                {% for entry in entries %}
                    <li><a href="/entries/{{ entry.id }}">{{ entry.title }}</a></li>
                {% endfor %}
            </ul>
        </body>
    </html>
''')

template_entry = Template('''
    <html>
        <body>
            <h1>{{ entry.title }}</h1>
            <p>{{ entry.content }}</p>
            <p>Last modified by {{ entry.lastModifiedBy }} at {{ entry.lastModifiedAt }}</p>
            <p>Contributors: {{ entry.contributors }}</p>
        </body>
    </html>
''')

template_edits = Template('''
    <html>
        <body>
            <h1>Edits</h1>
            <ul>
                {% for edit in edits %}
                    <li>
                        <p>Modified by {{ edit.modifiedBy }} at {{ edit.modifiedAt }}</p>
                        <p>Summary: {{ edit.summary }}</p>
                        <p>Diff: {{ edit.diff }}</p>
                    </li>
                {% endfor %}
            </ul>
        </body>
    </html>
''')

# Define the routes
@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    cursor.execute('SELECT id, title FROM entries')
    entries = cursor.fetchall()
    return template_entries.render(entries=entries)

@app.post("/entries", status_code=201)
async def create_entry(entry: Entry):
    cursor.execute('INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?)',
                   (entry.title, entry.content, entry.createdBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    cursor.execute('SELECT id, title, content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = last_insert_rowid()')
    new_entry = cursor.fetchone()
    return {
        "id": new_entry[0],
        "title": new_entry[1],
        "content": new_entry[2],
        "lastModifiedBy": new_entry[3],
        "lastModifiedAt": new_entry[4]
    }

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: int):
    cursor.execute('SELECT id, title, content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    cursor.execute('SELECT modifiedBy FROM edits WHERE entryId = ? ORDER BY modifiedAt DESC', (entryId,))
    contributors = [row[0] for row in cursor.fetchall()]
    contributors = list(set(contributors))
    return template_entry.render(entry={
        "id": entry[0],
        "title": entry[1],
        "content": entry[2],
        "lastModifiedBy": entry[3],
        "lastModifiedAt": entry[4],
        "contributors": ', '.join(contributors)
    })

@app.put("/entries/{entryId}")
async def update_entry(entryId: int, edit: EditEntry):
    cursor.execute('SELECT id, title, content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    cursor.execute('INSERT INTO edits (entryId, content, modifiedBy, summary, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entryId, edit.content, edit.modifiedBy, edit.summary, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (edit.content, edit.modifiedBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), entryId))
    conn.commit()
    cursor.execute('SELECT id, title, content, lastModifiedBy, lastModifiedAt FROM entries WHERE id = ?', (entryId,))
    updated_entry = cursor.fetchone()
    return {
        "id": updated_entry[0],
        "title": updated_entry[1],
        "content": updated_entry[2],
        "lastModifiedBy": updated_entry[3],
        "lastModifiedAt": updated_entry[4]
    }

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_edits(entryId: int):
    cursor.execute('SELECT id, title FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    cursor.execute('SELECT modifiedBy, summary, modifiedAt, content FROM edits WHERE entryId = ? ORDER BY modifiedAt DESC', (entryId,))
    edits = cursor.fetchall()
    edits_with_diff = []
    for i in range(len(edits)):
        if i == 0:
            edits_with_diff.append({
                "modifiedBy": edits[i][0],
                "summary": edits[i][1],
                "modifiedAt": edits[i][2],
                "diff": edits[i][3],
                "content": edits[i][3]
            })
        else:
            edits_with_diff.append({
                "modifiedBy": edits[i][0],
                "summary": edits[i][1],
                "modifiedAt": edits[i][2],
                "diff": edits[i][3],
                "content": edits[i][3]
            })
    return template_edits.render(edits=edits_with_diff)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)