from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi import status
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

# Create the tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS entries
    (id INTEGER PRIMARY KEY, title TEXT, content TEXT, createdBy TEXT, lastModifiedBy TEXT, lastModifiedAt TEXT)
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits
    (id INTEGER PRIMARY KEY, entryId INTEGER, content TEXT, modifiedBy TEXT, summary TEXT, modifiedAt TEXT,
    FOREIGN KEY (entryId) REFERENCES entries (id))
''')

# Commit the changes
conn.commit()

# Define the models
class Entry(BaseModel):
    title: str
    content: str
    createdBy: str

class Edit(BaseModel):
    content: str
    modifiedBy: str
    summary: str

# Define the templates
template = Template('''
<html>
    <body>
        <h1>Wiki Entries</h1>
        <ul>
        {% for entry in entries %}
            <li><a href="/entries/{{ entry.id }}">{{ entry.title }}</a></li>
        {% endfor %}
        </ul>
    </body>
</html>
''')

entry_template = Template('''
<html>
    <body>
        <h1>{{ entry.title }}</h1>
        <p>{{ entry.content }}</p>
        <p>Last modified by: {{ entry.lastModifiedBy }} at {{ entry.lastModifiedAt }}</p>
        <p>Contributors: {{ entry.contributors }}</p>
    </body>
</html>
''')

edits_template = Template('''
<html>
    <body>
        <h1>Edits for {{ entry.title }}</h1>
        <ul>
        {% for edit in edits %}
            <li>Modified by: {{ edit.modifiedBy }} at {{ edit.modifiedAt }} - {{ edit.summary }}</li>
        {% endfor %}
        </ul>
    </body>
</html>
''')

# Define the routes
@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    cursor.execute('SELECT * FROM entries')
    entries = cursor.fetchall()
    entries = [{'id': entry[0], 'title': entry[1], 'content': entry[2], 'createdBy': entry[3], 'lastModifiedBy': entry[4], 'lastModifiedAt': entry[5]} for entry in entries]
    return template.render(entries=entries)

@app.post("/entries", status_code=status.HTTP_201_CREATED)
async def create_entry(entry: Entry):
    cursor.execute('INSERT INTO entries (title, content, createdBy, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entry.title, entry.content, entry.createdBy, entry.createdBy, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    cursor.execute('SELECT * FROM entries WHERE title = ?', (entry.title,))
    new_entry = cursor.fetchone()
    return {'id': new_entry[0], 'title': new_entry[1], 'content': new_entry[2], 'lastModifiedBy': new_entry[4], 'lastModifiedAt': new_entry[5]}

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: int):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('SELECT modifiedBy, modifiedAt, summary FROM edits WHERE entryId = ?', (entryId,))
    edits = cursor.fetchall()
    contributors = [entry[3]]
    for edit in edits:
        contributors.append(edit[0])
    return entry_template.render(entry={'id': entry[0], 'title': entry[1], 'content': entry[2], 'createdBy': entry[3], 'lastModifiedBy': entry[4], 'lastModifiedAt': entry[5], 'contributors': ', '.join(contributors)})

@app.put("/entries/{entryId}")
async def update_entry(entryId: int, edit: Edit):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (edit.content, edit.modifiedBy, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), entryId))
    cursor.execute('INSERT INTO edits (entryId, content, modifiedBy, summary, modifiedAt) VALUES (?, ?, ?, ?, ?)',
                   (entryId, edit.content, edit.modifiedBy, edit.summary, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    updated_entry = cursor.fetchone()
    return {'id': updated_entry[0], 'title': updated_entry[1], 'content': updated_entry[2], 'lastModifiedBy': updated_entry[4], 'lastModifiedAt': updated_entry[5]}

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_edits(entryId: int):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('SELECT modifiedBy, modifiedAt, summary FROM edits WHERE entryId = ?', (entryId,))
    edits = cursor.fetchall()
    return edits_template.render(entry={'title': entry[1]}, edits=[{'modifiedBy': edit[0], 'modifiedAt': edit[1], 'summary': edit[2]} for edit in edits])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)