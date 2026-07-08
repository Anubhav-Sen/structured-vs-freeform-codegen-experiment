import os
import sqlite3
import json
from typing import List
from fastapi import FastAPI, Query, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Recommendation", description="Product recommendation service to provide a list of posted products searched by tag.", version="1.0.11")

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            tags TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# Pydantic model for request body
class ProductCreate(BaseModel):
    product_name: str
    tags: List[str]

# HTML template for response
templates = Jinja2Templates(directory=".")

@app.get("/recommender", response_class=HTMLResponse)
def get_recommendations(tags: str = Query(..., description="Tags to search for separated by comma.")):
    if not tags:
        raise HTTPException(status_code=400, detail="Tags parameter is required")
    
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
    if not tag_list:
        raise HTTPException(status_code=400, detail="At least one tag must be provided")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create query to find products that have at least one of the provided tags
    query = "SELECT product_name, tags FROM products WHERE "
    conditions = []
    for tag in tag_list:
        conditions.append("tags LIKE ?")
    
    query += " OR ".join(conditions)
    params = [f"%{tag}%" for tag in tag_list]
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    # Generate HTML response
    html_content = "<html><body><h1>Recommended Products</h1><ul>"
    for row in rows:
        product_name, stored_tags = row
        tag_list_stored = json.loads(stored_tags)
        tags_html = ", ".join([f"<span>{tag}</span>" for tag in tag_list_stored])
        html_content += f"<li><strong>{product_name}</strong> - Tags: {tags_html}</li>"
    html_content += "</ul></body></html>"
    
    return HTMLResponse(content=html_content)

@app.post("/recommender")
def post_product(product: ProductCreate):
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="Product name and tags are required")
    
    if not isinstance(product.tags, list) or len(product.tags) == 0:
        raise HTTPException(status_code=400, detail="Tags must be a non-empty list")
    
    # Convert tags list to JSON string for storage
    tags_json = json.dumps(product.tags)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (product_name, tags) VALUES (?, ?)",
        (product.product_name, tags_json)
    )
    conn.commit()
    conn.close()
    
    return {"message": "Product posted successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)