from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import sqlite3
import os
from typing import Dict, Any, List

app = FastAPI()

DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                name TEXT PRIMARY KEY,
                properties TEXT
            )
        ''')
        conn.commit()

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/add", status_code=201)
async def add(payload: Dict[str, str]):
    if "name" not in payload:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    name = payload["name"]
    properties = {k: v for k, v in payload.items() if k != "name"}

    with sqlite3.connect(DATABASE) as conn:
        conn.execute('''
            INSERT INTO products (name, properties) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET properties=excluded.properties
        ''', (name, str(properties)))
        conn.commit()

@app.get("/download")
async def download(name: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute('SELECT properties FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"data": row[0]}

@app.post("/upload")
async def upload(payload: Dict[str, str]):
    if "name" not in payload or "data" not in payload:
        raise HTTPException(status_code=400, detail="Invalid upload query")
    
    name = payload["name"]
    data = payload["data"]

    with sqlite3.connect(DATABASE) as conn:
        conn.execute('''
            INSERT INTO products (name, properties) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET properties=excluded.properties
        ''', (name, data))
        conn.commit()

@app.get("/search")
async def search(query: str = Query(...)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute('SELECT name, properties FROM products')
        results = []
        for row in cursor.fetchall():
            name, properties = row
            if query in name or query in properties:
                results.append({"name": name, **eval(properties)})
        return {"results": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)