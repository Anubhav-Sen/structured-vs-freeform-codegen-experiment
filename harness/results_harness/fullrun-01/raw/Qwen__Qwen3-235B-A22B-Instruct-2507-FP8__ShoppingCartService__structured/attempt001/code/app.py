import sqlite3
import os
import uuid
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from typing import List, Optional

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
        # Create cart_items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (
                cart_id TEXT,
                item_id INTEGER,
                count INTEGER,
                PRIMARY KEY (cart_id, item_id),
                FOREIGN KEY (cart_id) REFERENCES carts (cart_id)
            )
        """)
        conn.commit()

# Initialize database
init_db()

# Models
class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

class RetrieveCartRequest(BaseModel):
    cart_id: str

class CartItemResponse(BaseModel):
    item_id: int
    count: int

class RetrieveCartResponse(BaseModel):
    items: List[CartItemResponse]

# Routes
@app.post("/create_cart", status_code=201)
def create_cart():
    cart_id = str(uuid.uuid4())
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO carts (cart_id) VALUES (?)", (cart_id,))
            conn.commit()
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Failed to create cart")
    
    return {"cart_id": cart_id}

@app.post("/add_to_cart")
def add_to_cart(request: AddToCartRequest = Body(...)):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        # Check if cart exists
        cursor.execute("SELECT 1 FROM carts WHERE cart_id = ?", (request.cart_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Cart not found")
        
        # Check if item exists in cart
        cursor.execute(
            "SELECT count FROM cart_items WHERE cart_id = ? AND item_id = ?",
            (request.cart_id, request.item_id)
        )
        row = cursor.fetchone()
        
        new_count = request.count
        if row:
            new_count += row[0]
        
        # If new count is zero or negative, remove the item
        if new_count <= 0:
            cursor.execute(
                "DELETE FROM cart_items WHERE cart_id = ? AND item_id = ?",
                (request.cart_id, request.item_id)
            )
        else:
            # Otherwise, insert or update the item count
            cursor.execute("""
                INSERT INTO cart_items (cart_id, item_id, count)
                VALUES (?, ?, ?)
                ON CONFLICT(cart_id, item_id)
                DO UPDATE SET count = excluded.count
            """, (request.cart_id, request.item_id, new_count))
        
        conn.commit()
    
    return {}

@app.post("/retrieve_cart")
def retrieve_cart(request: RetrieveCartRequest = Body(...)):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        # Check if cart exists
        cursor.execute("SELECT 1 FROM carts WHERE cart_id = ?", (request.cart_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Cart not found")
        
        # Retrieve all items in the cart
        cursor.execute(
            "SELECT item_id, count FROM cart_items WHERE cart_id = ?",
            (request.cart_id,)
        )
        rows = cursor.fetchall()
        
        items = [{"item_id": row[0], "count": row[1]} for row in rows]
    
    return {"items": items}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)