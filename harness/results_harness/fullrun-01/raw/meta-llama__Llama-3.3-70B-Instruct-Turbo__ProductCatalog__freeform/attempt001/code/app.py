import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS products
    (name TEXT PRIMARY KEY, data TEXT)
''')
conn.commit()

class Product(BaseModel):
    name: str
    **kwargs: Any

class UploadData(BaseModel):
    name: str
    data: str

@app.post("/add")
async def add_product(product: Dict[str, str]):
    if 'name' not in product:
        raise HTTPException(status_code=400, detail="Name is required")
    name = product['name']
    data = str(product)
    cursor.execute('INSERT OR REPLACE INTO products (name, data) VALUES (?, ?)', (name, data))
    conn.commit()
    return {"message": "Product added successfully"}, 201

@app.get("/search")
async def search_products(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")
    cursor.execute('SELECT * FROM products')
    products = cursor.fetchall()
    results = []
    for product in products:
        name, data = product
        if query in name or query in data:
            results.append(eval(data))
    return {"results": results}, 200

@app.get("/download")
async def download_product(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Name is required")
    cursor.execute('SELECT data FROM products WHERE name = ?', (name,))
    product = cursor.fetchone()
    if product:
        return {"data": product[0]}, 200
    else:
        raise HTTPException(status_code=404, detail="Product not found")

@app.post("/upload")
async def upload_product(data: UploadData):
    if not data.name or not data.data:
        raise HTTPException(status_code=400, detail="Name and data are required")
    cursor.execute('INSERT OR REPLACE INTO products (name, data) VALUES (?, ?)', (data.name, data.data))
    conn.commit()
    return {"message": "Product uploaded successfully"}, 200

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)