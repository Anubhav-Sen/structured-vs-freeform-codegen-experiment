import os
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the products table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS products
    (id INTEGER PRIMARY KEY, product_name TEXT, tags TEXT)
''')
conn.commit()

# Define a Pydantic model for the product
class Product(BaseModel):
    product_name: str
    tags: List[str]

# Define the GET endpoint for retrieving products
@app.get("/recommender", response_class=HTMLResponse)
async def get_recommender(tags: str):
    # Split the tags by comma
    tags = [tag.strip() for tag in tags.split(',')]

    # Query the database for products that match at least one of the tags
    cursor.execute('''
        SELECT product_name, tags
        FROM products
        WHERE tags LIKE ?
    ''', ('%,' + tags[0] + ',%',))
    products = cursor.fetchall()

    # If there are multiple tags, query the database for each tag and combine the results
    for tag in tags[1:]:
        cursor.execute('''
            SELECT product_name, tags
            FROM products
            WHERE tags LIKE ?
        ''', ('%,' + tag + ',%',))
        products.extend(cursor.fetchall())

    # Remove duplicates by converting the list to a set and then back to a list
    products = list(set(products))

    # Render the products as HTML
    html = '<h1>Product Recommendations</h1>'
    for product in products:
        html += f'<p>{product[0]} - {product[1]}</p>'

    return HTMLResponse(content=html, status_code=200)

# Define the POST endpoint for creating a new product
@app.post("/recommender")
async def post_recommender(product: Product):
    # Check if the product name and tags are valid
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="Invalid product name or tags")

    # Insert the product into the database
    tags_str = ',' + ','.join(product.tags) + ','
    cursor.execute('''
        INSERT INTO products (product_name, tags)
        VALUES (?, ?)
    ''', (product.product_name, tags_str))
    conn.commit()

    return {"message": "Product created successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)