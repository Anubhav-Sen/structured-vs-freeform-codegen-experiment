from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import os
import json

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                data TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

@app.post("/add", status_code=201)
async def add(payload: dict[str, str]):
    if "name" not in payload or not isinstance(payload["name"], str):
        raise HTTPException(status_code=400, detail="Invalid input")
    
    name = payload["name"]
    data = json.dumps(payload)

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (name, data))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")

@app.get("/search", status_code=200)
async def search(query: str):
    if not isinstance(query, str) or not query:
        raise HTTPException(status_code=400, detail="Invalid query")

    results = []
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products')
        products = cursor.fetchall()
        
        for (data,) in products:
            product = json.loads(data)
            if query in product["name"] or any(query == str(value) for key, value in product.items() if key != "name"):
                results.append(product)

    return {"results": results}

@app.get("/download", status_code=200)
async def download(name: str):
    if not isinstance(name, str) or not name:
        raise HTTPException(status_code=400, detail="Invalid name")

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
        result = cursor.fetchone()
        
        if result is None:
            raise HTTPException(status_code=404, detail="Product not found")

    return {"data": result[0]}

@app.post("/upload", status_code=200)
async def upload(payload: dict[str, str]):
    if "name" not in payload or not isinstance(payload["name"], str):
        raise HTTPException(status_code=400, detail="Invalid input")
    
    name = payload["name"]
    data = json.dumps(payload)

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE products SET data = ? WHERE name = ?', (data, name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
        conn.commit()