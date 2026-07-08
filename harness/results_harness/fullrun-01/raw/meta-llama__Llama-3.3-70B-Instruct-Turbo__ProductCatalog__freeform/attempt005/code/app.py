import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS products
             (name text PRIMARY KEY, data text)''')
conn.commit()

class Product(BaseModel):
    name: str
    data: Dict[str, str]

@app.post("/add")
async def add_product(product: Dict[str, str]):
    if "name" not in product:
        raise HTTPException(status_code=400, detail="Name is required")
    c.execute("SELECT * FROM products WHERE name=?", (product["name"],))
    if c.fetchone():
        raise HTTPException(status_code=400, detail="Product already exists")
    data = {k: v for k, v in product.items() if k != "name"}
    c.execute("INSERT INTO products VALUES (?, ?)", (product["name"], str(data)))
    conn.commit()
    return {"message": "Product added successfully"}, 201

@app.get("/search")
async def search_products(query: str):
    c.execute("SELECT * FROM products")
    products = c.fetchall()
    results = []
    for product in products:
        data = eval(product[1])
        if query in product[0] or any(query == v for v in data.values()):
            results.append({"name": product[0], **data})
    return {"results": results}, 200

@app.get("/download")
async def download_product(name: str):
    c.execute("SELECT * FROM products WHERE name=?", (name,))
    product = c.fetchone()
    if not product:
        raise HTTPException(status_code=400, detail="Product not found")
    return {"data": product[1]}, 200

@app.post("/upload")
async def upload_product(product: Dict[str, str]):
    if "name" not in product or "data" not in product:
        raise HTTPException(status_code=400, detail="Name and data are required")
    c.execute("SELECT * FROM products WHERE name=?", (product["name"],))
    if not c.fetchone():
        raise HTTPException(status_code=400, detail="Product not found")
    c.execute("UPDATE products SET data=? WHERE name=?", (product["data"], product["name"]))
    conn.commit()
    return {"message": "Product updated successfully"}, 200

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)