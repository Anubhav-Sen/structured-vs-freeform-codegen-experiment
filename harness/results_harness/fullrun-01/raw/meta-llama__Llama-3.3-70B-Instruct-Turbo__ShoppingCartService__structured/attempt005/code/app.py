import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, List
import uuid
import os

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the carts table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS carts
    (cart_id TEXT PRIMARY KEY)
''')

# Create the items table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS items
    (cart_id TEXT, item_id INTEGER, count INTEGER,
    PRIMARY KEY (cart_id, item_id),
    FOREIGN KEY (cart_id) REFERENCES carts (cart_id))
''')

# Commit the changes
conn.commit()

# Define a model for the add to cart request body
class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

# Define a model for the retrieve cart request body
class RetrieveCartRequest(BaseModel):
    cart_id: str

# Define a model for the item in the cart
class ItemInCart(BaseModel):
    item_id: int
    count: int

# Create a new shopping cart
@app.post("/create_cart")
async def create_cart():
    # Generate a unique cart ID
    cart_id = str(uuid.uuid4())

    # Insert the cart ID into the carts table
    cursor.execute('INSERT INTO carts (cart_id) VALUES (?)', (cart_id,))
    conn.commit()

    # Return the cart ID
    return {"cart_id": cart_id}

# Add or remove items from the cart
@app.post("/add_to_cart")
async def add_to_cart(request: AddToCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the item already exists in the cart
    cursor.execute('SELECT * FROM items WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
    item = cursor.fetchone()

    # If the item already exists, update its count
    if item:
        new_count = item[2] + request.count
        if new_count <= 0:
            # If the new count is 0 or less, remove the item from the cart
            cursor.execute('DELETE FROM items WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
        else:
            # Otherwise, update the count
            cursor.execute('UPDATE items SET count = ? WHERE cart_id = ? AND item_id = ?', (new_count, request.cart_id, request.item_id))
    else:
        # If the item doesn't exist, add it to the cart
        if request.count > 0:
            cursor.execute('INSERT INTO items (cart_id, item_id, count) VALUES (?, ?, ?)', (request.cart_id, request.item_id, request.count))

    # Commit the changes
    conn.commit()

    # Return a success response
    return {"message": "Item added or removed successfully"}

# Retrieve all items in the cart
@app.post("/retrieve_cart")
async def retrieve_cart(request: RetrieveCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Retrieve all items in the cart
    cursor.execute('SELECT item_id, count FROM items WHERE cart_id = ?', (request.cart_id,))
    items = cursor.fetchall()

    # Convert the items to a list of ItemInCart models
    items_in_cart = [ItemInCart(item_id=item[0], count=item[1]) for item in items]

    # Return the items in the cart
    return {"items": items_in_cart}

# Start the web server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)