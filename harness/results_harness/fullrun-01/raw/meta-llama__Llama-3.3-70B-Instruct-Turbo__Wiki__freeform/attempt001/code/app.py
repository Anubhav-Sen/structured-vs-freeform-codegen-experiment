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
    CREATE TABLE IF NOT EXISTS entries (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        lastModifiedBy TEXT NOT NULL,
        lastModifiedAt TEXT NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS edits (
        id INTEGER PRIMARY KEY,
        entryId INTEGER NOT NULL,
        content TEXT NOT NULL,
        modifiedBy TEXT NOT NULL,
        summary TEXT NOT NULL,
        editedAt TEXT NOT NULL,
        FOREIGN KEY (entryId) REFERENCES entries (id)
    )
''')

# Commit the changes
conn.commit()

# Define the models
class Entry(BaseModel):
    id: Optional[int]
    title: str
    content: str
    lastModifiedBy: str
    lastModifiedAt: str

class Edit(BaseModel):
    id: Optional[int]
    entryId: int
    content: str
    modifiedBy: str
    summary: str
    editedAt: str

# Define the HTML templates
template = Template('''
<html>
    <body>
        <h1>{{ title }}</h1>
        <p>{{ content }}</p>
        <p>Last modified by {{ lastModifiedBy }} at {{ lastModifiedAt }}</p>
        <h2>Contributors:</h2>
        <ul>
            {% for contributor in contributors %}
                <li>{{ contributor }}</li>
            {% endfor %}
        </ul>
    </body>
</html>
''')

edits_template = Template('''
<html>
    <body>
        <h1>Edits for {{ title }}</h1>
        <ul>
            {% for edit in edits %}
                <li>
                    <p>Edited by {{ edit.modifiedBy }} at {{ edit.editedAt }}</p>
                    <p>Summary: {{ edit.summary }}</p>
                    <p>Diff:</p>
                    <pre>{{ edit.diff }}</pre>
                </li>
            {% endfor %}
        </ul>
    </body>
</html>
''')

entries_template = Template('''
<html>
    <body>
        <h1>Entries:</h1>
        <ul>
            {% for entry in entries %}
                <li>
                    <a href="/entries/{{ entry.id }}">{{ entry.title }}</a>
                </li>
            {% endfor %}
        </ul>
    </body>
</html>
''')

# Define the API endpoints
@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    cursor.execute('SELECT * FROM entries')
    entries = cursor.fetchall()
    entries_data = []
    for entry in entries:
        entries_data.append({
            'id': entry[0],
            'title': entry[1],
            'content': entry[2],
            'lastModifiedBy': entry[3],
            'lastModifiedAt': entry[4]
        })
    return entries_template.render(entries=entries_data)

@app.post("/entries", status_code=status.HTTP_201_CREATED)
async def create_entry(entry: Entry):
    cursor.execute('INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?)',
                   (entry.title, entry.content, entry.lastModifiedBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    cursor.execute('SELECT * FROM entries WHERE title = ? AND content = ? AND lastModifiedBy = ? AND lastModifiedAt = ?',
                   (entry.title, entry.content, entry.lastModifiedBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    new_entry = cursor.fetchone()
    return {
        'id': new_entry[0],
        'title': new_entry[1],
        'content': new_entry[2],
        'lastModifiedBy': new_entry[3],
        'lastModifiedAt': new_entry[4]
    }

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: int):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('SELECT modifiedBy FROM edits WHERE entryId = ? ORDER BY editedAt DESC', (entryId,))
    contributors = [row[0] for row in cursor.fetchall()]
    contributors = list(set(contributors))
    return template.render(title=entry[1], content=entry[2], lastModifiedBy=entry[3], lastModifiedAt=entry[4], contributors=contributors)

@app.put("/entries/{entryId}", status_code=status.HTTP_200_OK)
async def update_entry(entryId: int, edit: Edit):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?',
                   (edit.content, edit.modifiedBy, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), entryId))
    conn.commit()
    cursor.execute('INSERT INTO edits (entryId, content, modifiedBy, summary, editedAt) VALUES (?, ?, ?, ?, ?)',
                   (entryId, edit.content, edit.modifiedBy, edit.summary, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    updated_entry = cursor.fetchone()
    return {
        'id': updated_entry[0],
        'title': updated_entry[1],
        'content': updated_entry[2],
        'lastModifiedBy': updated_entry[3],
        'lastModifiedAt': updated_entry[4]
    }

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_edits(entryId: int):
    cursor.execute('SELECT * FROM entries WHERE id = ?', (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute('SELECT * FROM edits WHERE entryId = ? ORDER BY editedAt DESC', (entryId,))
    edits = cursor.fetchall()
    edits_data = []
    for edit in edits:
        edits_data.append({
            'id': edit[0],
            'entryId': edit[1],
            'content': edit[2],
            'modifiedBy': edit[3],
            'summary': edit[4],
            'editedAt': edit[5],
            'diff': 'Diff not implemented'
        })
    return edits_template.render(title=entry[1], edits=edits_data)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)