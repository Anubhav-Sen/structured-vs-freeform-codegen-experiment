import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import os
import uvicorn

# Create a new FastAPI application
app = FastAPI()

# Define a Pydantic model for the product
class Product(BaseModel):
    product_name: str
    tags: List[str]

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

# Define a function to get all products that match at least one of the provided tags
def get_products(tags):
    # Split the tags by comma
    tags = [tag.strip() for tag in tags.split(',')]
    
    # Query the database for products that match at least one of the tags
    cursor.execute('''
        SELECT product_name FROM products
        WHERE tags LIKE ?
    ''', ('%,' + tags[0] + ',%',))
    
    # Get the results
    results = cursor.fetchall()
    
    # If no results are found, try to find products that match any of the tags
    if not results:
        for tag in tags:
            cursor.execute('''
                SELECT product_name FROM products
                WHERE tags LIKE ?
            ''', ('%,' + tag + ',%',))
            results.extend(cursor.fetchall())
    
    # Return the results
    return [result[0] for result in results]

# Define a route for the GET /recommender endpoint
@app.get("/recommender")
async def get_recommender(tags: str):
    # Get the products that match at least one of the provided tags
    products = get_products(tags)
    
    # Render the products as HTML
    html = '<html><body><ul>'
    for product in products:
        html += '<li>' + product + '</li>'
    html += '</ul></body></html>'
    
    # Return the HTML
    return html

# Define a route for the POST /recommender endpoint
@app.post("/recommender")
async def post_recommender(product: Product):
    # Insert the product into the database
    cursor.execute('''
        INSERT INTO products (product_name, tags)
        VALUES (?, ?)
    ''', (product.product_name, ',' + ','.join(product.tags) + ','))
    
    # Commit the changes
    conn.commit()
    
    # Return a 200 status code
    return {'message': 'Product added successfully'}

# Run the application
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)