import os
import sqlite3
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
APP_SECRET = os.getenv("APP_SECRET")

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

# Initialize the database
init_db()

# Pydantic model for product input
class Product(BaseModel):
    product_name: str
    tags: list[str]

@app.post("/recommender", status_code=200)
async def add_product(product: Product):
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="Invalid input")
    
    tags_str = ','.join(product.tags)
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO products (product_name, tags) VALUES (?, ?)', 
                       (product.product_name, tags_str))
        conn.commit()
    return {"message": "Product added successfully"}

@app.get("/recommender", response_class=HTMLResponse)
async def get_recommendations(tags: str = Query(...)):
    tags_list = tags.split(',')
    tags_placeholder = ','.join('?' for _ in tags_list)
    
    query = f'SELECT product_name, tags FROM products WHERE tags LIKE {tags_placeholder}'
    params = [f'%{tag}%' for tag in tags_list]
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        products = cursor.fetchall()
    
    if not products:
        return HTMLResponse(content="<h1>No products found</h1>", status_code=200)
    
    response_content = "<h1>Recommended Products</h1><ul>"
    for product_name, tags in products:
        response_content += f"<li><a href='#'>{product_name}</a> - Tags: {tags}</li>"
    response_content += "</ul>"
    
    return HTMLResponse(content=response_content, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)