import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List

# Initialize FastAPI
app = FastAPI()

# Database setup
DATABASE = 'db.sqlite3'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                tags TEXT NOT NULL
            )
        ''')
        conn.commit()

# Pydantic model for product input
class Product(BaseModel):
    product_name: str
    tags: List[str]

# Initialize the database
init_db()

@app.get("/recommender", response_class=HTMLResponse)
async def get_recommendations(tags: str = Query(...)):
    tag_list = [tag.strip() for tag in tags.split(",")]
    products = []

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        for tag in tag_list:
            cursor.execute("SELECT product_name FROM products WHERE tags LIKE ?", ('%' + tag + '%',))
            products.extend([row[0] for row in cursor.fetchall()])

    # Render the HTML response
    html_content = "<html><body>"
    if products:
        html_content += "<h2>Recommended Products:</h2><ul>"
        for product in set(products):  # Use set to avoid duplicates
            html_content += f"<li>{product}</li>"
        html_content += "</ul>"
    else:
        html_content += "<h2>No products found.</h2>"
    html_content += "</body></html>"

    return HTMLResponse(content=html_content)

@app.post("/recommender")
async def post_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO products (product_name, tags) VALUES (?, ?)", 
                       (product.product_name, ','.join(product.tags)))
        conn.commit()
    return {"message": "Product added successfully."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)