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
    tag_list = [tag.strip() for tag in tags.split(',')]
    if not tag_list:
        return "<html><body>No products found.</body></html>"

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        placeholders = ', '.join('?' for _ in tag_list)
        query = f'SELECT product_name FROM products WHERE tags LIKE ' + ' OR '.join(['%' + tag + '%' for tag in tag_list])
        cursor.execute(query)
        products = cursor.fetchall()

    product_names = ''.join(f'<div>{product[0]}</div>' for product in products)
    return f"<html><body>{product_names}</body></html>"

@app.post("/recommender")
async def post_product(product: Product):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO products (product_name, tags) VALUES (?, ?)', (product.product_name, ','.join(product.tags)))
        conn.commit()
    return {"message": "Product added successfully."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)