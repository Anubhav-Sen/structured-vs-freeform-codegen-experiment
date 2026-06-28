import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
DATABASE = 'db.sqlite3'

# Create the database and the products table if it doesn't exist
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

init_db()

class Product(BaseModel):
    product_name: str
    tags: list[str]

@app.post("/recommender")
async def add_product(product: Product):
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO products (product_name, tags) VALUES (?, ?)', 
                       (product.product_name, ','.join(product.tags)))
        conn.commit()
    
    return {"message": "Product added successfully"}

@app.get("/recommender", response_class=HTMLResponse)
async def get_recommendations(tags: str = Query(...)):
    tag_list = tags.split(',')
    tag_list = [tag.strip() for tag in tag_list if tag.strip()]
    
    if not tag_list:
        return HTMLResponse(content="<html><body>No tags provided.</body></html>", status_code=200)

    query = "SELECT product_name FROM products WHERE " + " OR ".join("tags LIKE ?" for _ in tag_list)
    parameters = ['%' + tag + '%' for tag in tag_list]

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, parameters)
        products = cursor.fetchall()

    product_names = ''.join(f'<div>{product[0]}</div>' for product in products)
    return HTMLResponse(content=f"<html><body>{product_names}</body></html>", status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)