from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Extra
import sqlite3
import os
import json

app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute('''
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
    __root__: dict[str, str] = {}

    class Config:
        extra = Extra.allow

@app.post("/add", status_code=201)
async def add_product(product: Product):
    product_data = json.dumps(product.__root__)
    with sqlite3.connect(DATABASE) as conn:
        try:
            conn.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, product_data))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")

@app.get("/search", status_code=200)
async def search_products(query: str = Query(...)):
    if not query:
        raise HTTPException(status_code=400, detail="Invalid query")
    
    results = []
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute('SELECT name, data FROM products')
        for row in cursor.fetchall():
            name, data = row
            product_data = json.loads(data)
            if query in name or any(query == value for value in product_data.values()):
                results.append({"name": name, **product_data})

    return {"results": results}

@app.get("/download", status_code=200)
async def download_product(name: str):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute('SELECT data FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"data": row[0]}

@app.post("/upload", status_code=200)
async def upload_product(product: Product):
    product_data = json.dumps(product.__root__)
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute('SELECT COUNT(*) FROM products WHERE name = ?', (product.name,))
        if cursor.fetchone()[0] == 0:
            raise HTTPException(status_code=400, detail="Product does not exist")
        conn.execute('UPDATE products SET data = ? WHERE name = ?', (product_data, product.name))
        conn.commit()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)