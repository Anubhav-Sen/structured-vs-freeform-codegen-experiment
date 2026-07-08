import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Extra
from typing import Any, Dict, List, Optional

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET")

# Initialize FastAPI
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
    data: Dict[str, Any] = {}

    class Config:
        extra = Extra.allow

@app.post("/add", status_code=201)
async def add_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, str(product.data)))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")

@app.get("/search", response_model=Dict[str, List[Product]], status_code=200)
async def search_products(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Invalid search query")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT name, data FROM products')
        rows = cursor.fetchall()
        
        results = []
        for name, data in rows:
            if query.lower() in name.lower() or query.lower() in data.lower():
                results.append(Product(name=name, data=eval(data)))
        
        return {"results": results}

@app.get("/download", response_model=Dict[str, str], status_code=200)
async def download_product(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Invalid product name")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return {"data": row[0]}

@app.post("/upload", status_code=200)
async def upload_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE products SET data = ? WHERE name = ?', (str(product.data), product.name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Product not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)