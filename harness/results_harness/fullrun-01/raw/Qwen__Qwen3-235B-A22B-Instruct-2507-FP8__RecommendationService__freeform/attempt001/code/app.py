import os
import sqlite3
import json
from typing import List
from fastapi import FastAPI, Query, Body, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI()

# Templates for HTML response
templates = Jinja2Templates(directory=".")

# In-memory storage won't work, so we use SQLite
DB_PATH = "db.sqlite3"

# Initialize database
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            tags TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Call init_db when the app starts
@app.on_event("startup")
def on_startup():
    init_db()

class ProductRequest(BaseModel):
    product_name: str
    tags: List[str]

@app.post("/recommender")
def post_product(product: ProductRequest = Body(...)):
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="product_name and tags are required")
    
    # Convert tags list to comma-separated string for storage
    tags_str = ",".join(product.tags)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (product_name, tags) VALUES (?, ?)",
        (product.product_name, tags_str)
    )
    conn.commit()
    conn.close()
    
    return {"status": "success"}

@app.get("/recommender", response_class=HTMLResponse)
def get_products(tags: str = Query(...)):
    if not tags:
        raise HTTPException(status_code=400, detail="tags query parameter is required")
    
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
    if not tag_list:
        raise HTTPException(status_code=400, detail="At least one valid tag is required")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # This allows us to access columns by name
    cursor = conn.cursor()
    
    # Build query to find products that have at least one matching tag
    placeholders = ",".join("?" * len(tag_list))
    query = f"""
        SELECT DISTINCT product_name, tags 
        FROM products 
        WHERE EXISTS (
            SELECT 1 FROM (
                SELECT trim(value) as t FROM json_each('[' || replace(tags, ',', '","') || ']')
            ) AS tag_table
            WHERE tag_table.t IN ({placeholders})
        )
    """
    cursor.execute(query, tag_list)
    rows = cursor.fetchall()
    conn.close()
    
    # Generate HTML response
    html_content = "<html><body><h2>Recommended Products</h2><ul>"
    for row in rows:
        product_name = row["product_name"]
        # Create a simple link (using product name as both text and href for demo)
        link = f"/product/{product_name.replace(' ', '_')}"
        html_content += f"<li><a href='{link}'>{product_name}</a></li>"
    html_content += "</ul></body></html>"
    
    return HTMLResponse(content=html_content)

# If the templates directory doesn't exist, we need to serve the HTML directly
# So we don't actually need a separate HTML template file

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)