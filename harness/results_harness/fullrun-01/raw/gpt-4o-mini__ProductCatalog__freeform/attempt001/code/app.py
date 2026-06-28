from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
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

class Product(BaseModel):
    name: str
    data: dict = Field(default_factory=dict)

@app.post("/add", status_code=201)
async def add_product(product: Product):
    if not product.name:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, json.dumps(product.data)))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")
    
    return {"message": "Product added successfully"}

@app.get("/search", status_code=200)
async def search_products(query: str = Query(...)):
    if not query:
        raise HTTPException(status_code=400, detail="Invalid query")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT name, data FROM products')
        products = cursor.fetchall()
    
    results = []
    for name, data in products:
        if query.lower() in name.lower() or query.lower() in json.loads(data).values():
            results.append({"name": name, **json.loads(data)})
    
    return {"results": results}

@app.get("/download", status_code=200)
async def download_product(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Invalid name")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
        result = cursor.fetchone()
    
    if result is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {"data": result[0]}

@app.post("/upload", status_code=200)
async def upload_product(product: Product):
    if not product.name or not product.data:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('REPLACE INTO products (name, data) VALUES (?, ?)', (product.name, json.dumps(product.data)))
        conn.commit()
    
    return {"message": "Product data updated successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)