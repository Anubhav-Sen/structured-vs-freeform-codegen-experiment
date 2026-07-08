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
conn.close()

class Product(BaseModel):
    name: str
    data: Dict[str, str]

class SearchQuery(BaseModel):
    query: str

class UploadData(BaseModel):
    name: str
    data: str

@app.post("/add")
async def add_product(product: Dict[str, str]):
    if 'name' not in product:
        raise HTTPException(status_code=400, detail="Name is required")

    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    # Check if product already exists
    c.execute("SELECT * FROM products WHERE name=?", (product['name'],))
    if c.fetchone():
        raise HTTPException(status_code=400, detail="Product already exists")

    # Store product data as a JSON string
    import json
    product_data = json.dumps(product)

    c.execute("INSERT INTO products VALUES (?, ?)", (product['name'], product_data))
    conn.commit()
    conn.close()

    return {"message": "Product added successfully"}, 201

@app.get("/search")
async def search_products(query: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    c.execute("SELECT * FROM products")
    products = c.fetchall()

    results = []
    for product in products:
        product_data = product[1]
        import json
        product_dict = json.loads(product_data)

        # Check if query is a substring of the product's name or equals any of its property values
        if query in product_dict['name'] or query in product_dict.values():
            results.append(product_dict)

    conn.close()

    return {"results": results}

@app.get("/download")
async def download_product(name: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    c.execute("SELECT * FROM products WHERE name=?", (name,))
    product = c.fetchone()

    if not product:
        raise HTTPException(status_code=400, detail="Product not found")

    product_data = product[1]

    conn.close()

    return {"data": product_data}

@app.post("/upload")
async def upload_product(data: UploadData):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    # Check if product already exists
    c.execute("SELECT * FROM products WHERE name=?", (data.name,))
    if not c.fetchone():
        raise HTTPException(status_code=400, detail="Product not found")

    c.execute("UPDATE products SET data=? WHERE name=?", (data.data, data.name))
    conn.commit()
    conn.close()

    return {"message": "Product updated successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)