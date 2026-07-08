from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import sqlite3
import os
import json

app = FastAPI()

DATABASE = 'db.sqlite3'

# Create the database and the products table if it doesn't exist
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                name TEXT PRIMARY KEY,
                data TEXT
            )
        ''')
        conn.commit()

init_db()

class Product(BaseModel):
    name: str
    data: dict

@app.post("/add", status_code=201)
async def add_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product.name, json.dumps(product.data)))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Product already exists")
    return {"message": "Product successfully added"}

@app.get("/download")
async def download_product(name: str = Query(...)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"data": row[0]}

@app.post("/upload")
async def upload_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE products SET data = ? WHERE name = ?', (json.dumps(product.data), product.name))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Product not found")
        conn.commit()
    return {"message": "The product with the given name was updated."}

@app.get("/search")
async def search_products(query: str = Query(...)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT name, data FROM products')
        rows = cursor.fetchall()
        results = []
        for name, data in rows:
            if query.lower() in name.lower() or query.lower() in json.loads(data).values():
                results.append({"name": name, **json.loads(data)})
        return {"results": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)