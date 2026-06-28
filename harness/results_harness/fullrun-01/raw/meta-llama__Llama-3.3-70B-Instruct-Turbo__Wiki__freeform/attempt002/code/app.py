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

# Define the HTML templates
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
        <p>Last modified by {{ entry.lastModifiedBy }} at {{ entry.lastModifiedAt }}</p>
        <p>Contributors:</p>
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
        <h1>Edits for {{ entry.title }}</h1>
        <ul>
            {% for edit in edits %}
                <li>
                    <p>Modified by {{ edit.modifiedBy }}: {{ edit.summary }}</p>
                    <p>Diff:</p>
                    <pre>{{ edit.diff }}</pre>
                </li>
            {% endfor %}
        </ul>
    </body>
</html>
''')

# Define the API endpoints
@app.get("/entries", response_class=HTMLResponse)
async def get_entries():
    cursor.execute("SELECT * FROM entries")
    entries = cursor.fetchall()
    entries = [{"id": entry[0], "title": entry[1], "content": entry[2], "lastModifiedBy": entry[3], "lastModifiedAt": entry[4]} for entry in entries]
    return template.render(entries=entries)

@app.post("/entries", status_code=status.HTTP_201_CREATED)
async def create_entry(entry: Entry):
    cursor.execute("INSERT INTO entries (title, content, lastModifiedBy, lastModifiedAt) VALUES (?, ?, ?, ?)", (entry.title, entry.content, entry.lastModifiedBy, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    cursor.execute("SELECT * FROM entries WHERE title = ? AND content = ? AND lastModifiedBy = ? AND lastModifiedAt = ?", (entry.title, entry.content, entry.lastModifiedBy, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    new_entry = cursor.fetchone()
    return {"id": new_entry[0], "title": new_entry[1], "content": new_entry[2], "lastModifiedBy": new_entry[3], "lastModifiedAt": new_entry[4]}

@app.get("/entries/{entryId}", response_class=HTMLResponse)
async def get_entry(entryId: int):
    cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute("SELECT modifiedBy FROM edits WHERE entryId = ? ORDER BY id DESC", (entryId,))
    contributors = [row[0] for row in cursor.fetchall()]
    contributors = list(set(contributors))
    return entry_template.render(entry={"id": entry[0], "title": entry[1], "content": entry[2], "lastModifiedBy": entry[3], "lastModifiedAt": entry[4]}, contributors=contributors)

@app.put("/entries/{entryId}")
async def update_entry(entryId: int, edit: Edit):
    cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute("INSERT INTO edits (entryId, content, modifiedBy, summary) VALUES (?, ?, ?, ?)", (entryId, edit.content, edit.modifiedBy, edit.summary))
    conn.commit()
    cursor.execute("UPDATE entries SET content = ?, lastModifiedBy = ?, lastModifiedAt = ? WHERE id = ?", (edit.content, edit.modifiedBy, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), entryId))
    conn.commit()
    cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
    updated_entry = cursor.fetchone()
    return {"id": updated_entry[0], "title": updated_entry[1], "content": updated_entry[2], "lastModifiedBy": updated_entry[3], "lastModifiedAt": updated_entry[4]}

@app.get("/entries/{entryId}/edits", response_class=HTMLResponse)
async def get_edits(entryId: int):
    cursor.execute("SELECT * FROM entries WHERE id = ?", (entryId,))
    entry = cursor.fetchone()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    cursor.execute("SELECT * FROM edits WHERE entryId = ? ORDER BY id DESC", (entryId,))
    edits = cursor.fetchall()
    edits = [{"id": edit[0], "entryId": edit[1], "content": edit[2], "modifiedBy": edit[3], "summary": edit[4]} for edit in edits]
    # Calculate the diff for each edit
    for i in range(len(edits)):
        if i == 0:
            edits[i]["diff"] = edits[i]["content"]
        else:
            edits[i]["diff"] = ""
            for j in range(min(len(edits[i]["content"]), len(edits[i-1]["content"]))):
                if edits[i]["content"][j] != edits[i-1]["content"][j]:
                    edits[i]["diff"] += f"- {edits[i-1]['content'][j]}\n+ {edits[i]['content'][j]}\n"
            if len(edits[i]["content"]) > len(edits[i-1]["content"]):
                edits[i]["diff"] += f"+ {edits[i]['content'][len(edits[i-1]['content']):]}\n"
            elif len(edits[i]["content"]) < len(edits[i-1]["content"]):
                edits[i]["diff"] += f"- {edits[i-1]['content'][len(edits[i]['content']):]}\n"
    return edits_template.render(entry={"id": entry[0], "title": entry[1], "content": entry[2], "lastModifiedBy": entry[3], "lastModifiedAt": entry[4]}, edits=edits)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)