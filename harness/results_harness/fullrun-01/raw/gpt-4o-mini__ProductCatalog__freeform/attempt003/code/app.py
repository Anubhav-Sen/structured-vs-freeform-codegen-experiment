from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Extra
import sqlite3
import os
import json

app = FastAPI()

DATABASE = 'db.sqlite3'

# Create a database connection and table if it doesn't exist
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            data TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

class Product(BaseModel):
    name: str
    __root__: dict[str, str] = {}

    class Config:
        extra = Extra.allow

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/add", status_code=201)
async def add_product(product: Product):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, json.dumps(product.__root__)))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Product already exists")
    finally:
        conn.close()

@app.get("/search", response_model=dict)
async def search_products(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Invalid query")
    
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT name, data FROM products')
    results = []
    for name, data in cursor.fetchall():
        product_data = json.loads(data)
        if query in name or any(query == value for value in product_data.values()):
            results.append({"name": name, **product_data})
    conn.close()
    return {"results": results}

@app.get("/download", response_model=dict)
async def download_product(name: str):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    conn.close()
    return {"data": row[0]}

@app.post("/upload", status_code=200)
async def upload_product(product: Product):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    try:
        cursor.execute('UPDATE products SET data = ? WHERE name = ?', (json.dumps(product.__root__), product.name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
        conn.commit()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)