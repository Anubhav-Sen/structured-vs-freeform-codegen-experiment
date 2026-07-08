import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the products table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        name TEXT PRIMARY KEY,
        data TEXT
    )
''')

# Commit the changes
conn.commit()

# Define a Pydantic model for the product
class Product(BaseModel):
    name: str
    data: Dict[str, str]

# Define a Pydantic model for the search results
class SearchResult(BaseModel):
    results: List[Dict[str, str]]

# Define a route to add a new product to the catalog
@app.post("/add")
async def add_product(product: Dict[str, str]):
    # Check if the product has a name
    if 'name' not in product:
        raise HTTPException(status_code=400, detail="Invalid input")

    # Check if the product already exists
    cursor.execute('SELECT * FROM products WHERE name = ?', (product['name'],))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Product already exists")

    # Add the product to the database
    cursor.execute('INSERT INTO products (name, data) VALUES (?, ?)', (product['name'], str(product)))
    conn.commit()

    # Return a 201 status code
    return {"message": "Product successfully added"}, 201

# Define a route to download the entire current catalog for a given product name
@app.get("/download")
async def download_catalog(name: str):
    # Check if the product exists
    cursor.execute('SELECT * FROM products WHERE name = ?', (name,))
    product = cursor.fetchone()
    if not product:
        raise HTTPException(status_code=400, detail="Product not found")

    # Return the product data
    return {"data": product[1]}

# Define a route to upload data for a product with the given name in the catalog
@app.post("/upload")
async def upload_data(data: Dict[str, str]):
    # Check if the product has a name and data
    if 'name' not in data or 'data' not in data:
        raise HTTPException(status_code=400, detail="Invalid upload query")

    # Update the product data in the database
    cursor.execute('UPDATE products SET data = ? WHERE name = ?', (data['data'], data['name']))
    conn.commit()

    # Return a 200 status code
    return {"message": "The product with the given name was updated."}

# Define a route to search for products in the catalog
@app.get("/search")
async def search_products(query: str):
    # Initialize an empty list to store the search results
    results = []

    # Query the database for products that match the search query
    cursor.execute('SELECT * FROM products')
    products = cursor.fetchall()
    for product in products:
        # Check if the product name or data matches the search query
        if query in product[0] or query in product[1]:
            # Add the product to the search results
            results.append(eval(product[1]))

    # Return the search results
    return {"results": results}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)