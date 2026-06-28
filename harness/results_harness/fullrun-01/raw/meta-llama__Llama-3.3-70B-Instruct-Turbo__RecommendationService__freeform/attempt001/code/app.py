import os
import sqlite3
from fastapi import FastAPI, HTTPException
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

# Commit the changes
conn.commit()

# Define a Pydantic model for the product
class Product(BaseModel):
    product_name: str
    tags: List[str]

# Define the GET endpoint for retrieving products by tags
@app.get("/recommender")
async def get_products(tags: str):
    # Split the tags by comma
    tags = [tag.strip() for tag in tags.split(',')]

    # Query the database for products that match at least one of the provided tags
    cursor.execute('''
        SELECT product_name, tags FROM products
        WHERE tags LIKE ?
    ''', ('%,' + tags[0] + ',%',))

    # Fetch all the rows from the query
    rows = cursor.fetchall()

    # Initialize an empty list to store the matching products
    matching_products = []

    # Iterate over the rows
    for row in rows:
        # Extract the product name and tags
        product_name, product_tags = row

        # Split the product tags by comma
        product_tags = [tag.strip() for tag in product_tags.split(',')]

        # Check if any of the provided tags match the product tags
        if any(tag in product_tags for tag in tags):
            # Add the product to the list of matching products
            matching_products.append((product_name, product_tags))

    # Return the matching products in HTML format
    html = '<html><body>'
    for product in matching_products:
        html += f'<p>Product: {product[0]}<br>Tags: {", ".join(product[1])}</p>'
    html += '</body></html>'
    return html

# Define the POST endpoint for creating a new product
@app.post("/recommender")
async def create_product(product: Product):
    # Check if the product name and tags are valid
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail='Invalid product name or tags')

    # Join the tags by comma
    tags = ','.join(product.tags)

    # Insert the product into the database
    cursor.execute('''
        INSERT INTO products (product_name, tags)
        VALUES (?, ?)
    ''', (product.product_name, tags))

    # Commit the changes
    conn.commit()

    # Return a 200 response indicating a successful operation
    return {'message': 'Product created successfully'}

# Run the application on port 5000
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)