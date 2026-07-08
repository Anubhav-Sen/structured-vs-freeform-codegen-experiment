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
    **kwargs: Any

class UploadProduct(BaseModel):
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

    # Convert product to JSON string
    import json
    product_json = json.dumps(product)

    # Insert product into database
    c.execute("INSERT INTO products VALUES (?, ?)", (product['name'], product_json))
    conn.commit()
    conn.close()

    return {"message": "Product added successfully"}, 201

@app.get("/search")
async def search_products(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")

    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    c.execute("SELECT * FROM products")
    products = c.fetchall()
    conn.close()

    results = []
    for product in products:
        import json
        product_dict = json.loads(product[1])
        for key, value in product_dict.items():
            if query in value:
                results.append(product_dict)
                break

    return {"results": results}, 200

@app.get("/download")
async def download_product(name: str):
    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    c.execute("SELECT * FROM products WHERE name=?", (name,))
    product = c.fetchone()
    conn.close()

    if not product:
        raise HTTPException(status_code=400, detail="Product not found")

    return {"data": product[1]}, 200

@app.post("/upload")
async def upload_product(product: UploadProduct):
    if not product.name or not product.data:
        raise HTTPException(status_code=400, detail="Name and data are required")

    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()

    # Check if product already exists
    c.execute("SELECT * FROM products WHERE name=?", (product.name,))
    if not c.fetchone():
        raise HTTPException(status_code=400, detail="Product does not exist")

    # Update product in database
    c.execute("UPDATE products SET data=? WHERE name=?", (product.data, product.name))
    conn.commit()
    conn.close()

    return {"message": "Product uploaded successfully"}, 200

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)