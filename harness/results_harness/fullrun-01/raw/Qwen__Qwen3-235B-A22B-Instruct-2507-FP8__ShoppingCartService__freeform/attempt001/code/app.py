import sqlite3
import os
import json
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import List, Dict, Any

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        # Create carts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS carts (
                cart_id TEXT PRIMARY KEY
            )
        """)
        # Create items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items (
                cart_id TEXT,
                item_id INTEGER,
                count INTEGER,
                PRIMARY KEY (cart_id, item_id),
                FOREIGN KEY (cart_id) REFERENCES carts (cart_id)
            )
        """)
        conn.commit()

# Pydantic models
class CreateCartResponse(BaseModel):
    cart_id: str

class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

class RetrieveCartItem(BaseModel):
    item_id: int
    count: int

class RetrieveCartResponse(BaseModel):
    items: List[RetrieveCartItem]

class RetrieveCartRequest(BaseModel):
    cart_id: str

# Helper function to get a new cart ID
def generate_cart_id() -> str:
    import uuid
    return str(uuid.uuid4())

# Endpoint: Create a new cart
@app.post("/create_cart", response_model=CreateCartResponse, status_code=201)
async def create_cart():
    cart_id = generate_cart_id()
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO carts (cart_id) VALUES (?)", (cart_id,))
            conn.commit()
        return {"cart_id": cart_id}
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail="Failed to create cart")

# Endpoint: Add or remove items from a cart
@app.post("/add_to_cart", status_code=200)
async def add_to_cart(request: AddToCartRequest):
    cart_id = request.cart_id
    item_id = request.item_id
    change_count = request.count

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        # Check if cart exists
        cursor.execute("SELECT 1 FROM carts WHERE cart_id = ?", (cart_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Cart not found")
        
        # Get current count
        cursor.execute("SELECT count FROM items WHERE cart_id = ? AND item_id = ?", (cart_id, item_id))
        row = cursor.fetchone()
        
        new_count = change_count
        if row:
            new_count += row[0]
        
        # If new count is zero or negative, remove the item
        if new_count <= 0:
            cursor.execute("DELETE FROM items WHERE cart_id = ? AND item_id = ?", (cart_id, item_id))
        else:
            # Insert or update item count
            cursor.execute("""
                INSERT INTO items (cart_id, item_id, count)
                VALUES (?, ?, ?)
                ON CONFLICT(cart_id, item_id) DO UPDATE SET count = excluded.count
            """, (cart_id, item_id, new_count))
        
        conn.commit()
    
    return {}

# Endpoint: Retrieve all items in a cart
@app.post("/retrieve_cart", response_model=RetrieveCartResponse, status_code=200)
async def retrieve_cart(request: RetrieveCartRequest):
    cart_id = request.cart_id
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        # Check if cart exists
        cursor.execute("SELECT 1 FROM carts WHERE cart_id = ?", (cart_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Cart not found")
        
        # Retrieve all items in the cart
        cursor.execute("SELECT item_id, count FROM items WHERE cart_id = ?", (cart_id,))
        rows = cursor.fetchall()
        
        items = [{"item_id": item_id, "count": count} for item_id, count in rows]
    
    return {"items": items}

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)