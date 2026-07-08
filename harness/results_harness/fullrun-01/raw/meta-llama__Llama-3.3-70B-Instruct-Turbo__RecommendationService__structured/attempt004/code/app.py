import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os

# Create a FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the products table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS products
    (id INTEGER PRIMARY KEY, product_name TEXT, tags TEXT)
''')

# Define a Pydantic model for the product
class Product(BaseModel):
    product_name: str
    tags: list[str]

# Define a route for posting a new product
@app.post("/recommender")
async def post_product(product: Product):
    # Insert the product into the database
    cursor.execute('''
        INSERT INTO products (product_name, tags)
        VALUES (?, ?)
    ''', (product.product_name, ','.join(product.tags)))
    conn.commit()
    return {"message": "Product posted successfully"}

# Define a route for getting product recommendations
@app.get("/recommender")
async def get_recommendations(tags: str):
    # Split the tags query parameter into a list of tags
    tags_list = [tag.strip() for tag in tags.split(',')]

    # Query the database for products that match at least one of the tags
    cursor.execute('''
        SELECT product_name
        FROM products
        WHERE tags LIKE ?
    ''', ('%'+tags_list[0]+'%',))
    products = cursor.fetchall()

    # If there are more tags, query the database for products that match any of the tags
    for tag in tags_list[1:]:
        cursor.execute('''
            SELECT product_name
            FROM products
            WHERE tags LIKE ?
        ''', ('%'+tag+'%',))
        products.extend(cursor.fetchall())

    # Remove duplicates from the list of products
    products = list(set([product[0] for product in products]))

    # Render the product names into an HTML list
    html = "<html><body><ul>"
    for product in products:
        html += "<li>" + product + "</li>"
    html += "</ul></body></html>"

    # Return the HTML response
    return HTMLResponse(content=html, status_code=200)

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)