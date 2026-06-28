import os
import sqlite3
from typing import List
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from jinja2 import Template

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                tags TEXT NOT NULL
            )
        """)
        conn.commit()

# Pydantic model for POST request
class ProductRequest(BaseModel):
    product_name: str
    tags: List[str]

# HTML template for rendering results
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Product Recommendations</title>
</head>
<body>
    <h1>Recommended Products</h1>
    {% if products %}
        <ul>
        {% for product in products %}
            <li>
                <a href="/product/{{ product.id }}">{{ product.name }}</a>
                <span>Tags: {{ product.tags }}</span>
            </li>
        {% endfor %}
        </ul>
    {% else %}
        <p>No products found matching the given tags.</p>
    {% endif %}
</body>
</html>
"""

template = Template(HTML_TEMPLATE)

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/recommender")
def post_product(product: ProductRequest):
    if not product.product_name or not product.tags:
        raise HTTPException(status_code=400, detail="product_name and tags are required")
    
    # Convert tags list to comma-separated string for storage
    tags_str = ",".join([tag.strip().lower() for tag in product.tags if tag.strip()])
    if not tags_str:
        raise HTTPException(status_code=400, detail="At least one valid tag is required")
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (product_name, tags) VALUES (?, ?)",
            (product.product_name, tags_str)
        )
        conn.commit()
    
    return {"status": "success"}

@app.get("/recommender", response_class=HTMLResponse)
def get_recommender(tags: str = Query(...)):
    if not tags.strip():
        raise HTTPException(status_code=400, detail="Tags parameter is required")
    
    requested_tags = [tag.strip().lower() for tag in tags.split(",") if tag.strip()]
    if not requested_tags:
        raise HTTPException(status_code=400, detail="At least one valid tag is required")
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT product_name, tags, id FROM products")
        rows = cursor.fetchall()
    
    # Find products that match at least one of the requested tags
    matched_products = []
    for row in rows:
        product_name, stored_tags, product_id = row
        stored_tag_list = stored_tags.split(",")
        if any(requested_tag in stored_tag_list for requested_tag in requested_tags):
            matched_products.append({
                "name": product_name,
                "tags": stored_tags,
                "id": product_id
            })
    
    # Render HTML response
    html_content = template.render(products=matched_products)
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    # Ensure the secret is available
    _ = os.getenv("APP_SECRET")
    uvicorn.run(app, host="0.0.0.0", port=5000)