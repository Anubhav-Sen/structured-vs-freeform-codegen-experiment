import os
import json
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, Any, List

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "default_secret")

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                name TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

class Product(BaseModel):
    name: str
    data: Dict[str, Any]

@app.post("/add", status_code=201)
async def add_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, json.dumps(product.data)))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")

@app.get("/download")
async def download_product(name: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        if row:
            return {"data": row[0]}
        raise HTTPException(status_code=404, detail="Product not found")

@app.post("/upload")
async def upload_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE products SET data = ? WHERE name = ?', (json.dumps(product.data), product.name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Product not found")
        conn.commit()
        return {"detail": "Product updated"}

@app.get("/search")
async def search_products(query: str = Query(...)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT name, data FROM products')
        rows = cursor.fetchall()
        results = []
        for name, data in rows:
            if query in name or query in json.loads(data).values():
                results.append({"name": name, **json.loads(data)})
        return {"results": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)