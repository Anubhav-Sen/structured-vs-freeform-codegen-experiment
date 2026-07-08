import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from starlette.responses import HTMLResponse
import os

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
    cursor.execute('''
        SELECT * FROM products
        WHERE tags LIKE ?
    ''', ('%,' + tags + ',',))
    products = cursor.fetchall()
    return products

# Define a function to post a new product along with its tags
def post_product(product):
    cursor.execute('''
        INSERT INTO products (product_name, tags)
        VALUES (?, ?)
    ''', (product.product_name, ','.join(product.tags)))
    conn.commit()

# Define the GET /recommender endpoint
@app.get("/recommender", response_class=HTMLResponse)
async def get_recommender(tags: str):
    # Split the tags by comma
    tags = tags.split(',')
    # Strip any leading or trailing whitespace from the tags
    tags = [tag.strip() for tag in tags]
    # Get all products that match at least one of the provided tags
    products = []
    for tag in tags:
        products.extend(get_products(tag))
    # Remove duplicates
    products = list(set(products))
    # Render the recommendations as HTML
    html = '''
    <html>
    <body>
    <h1>Recommendations</h1>
    <ul>
    '''
    for product in products:
        html += f'''
        <li>{product[1]} (Tags: {product[2]})</li>
        '''
    html += '''
    </ul>
    </body>
    </html>
    '''
    return HTMLResponse(content=html, status_code=200)

# Define the POST /recommender endpoint
@app.post("/recommender", status_code=200)
async def post_recommender(product: Product):
    # Post the new product along with its tags
    post_product(product)
    return {"message": "Product posted successfully"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)