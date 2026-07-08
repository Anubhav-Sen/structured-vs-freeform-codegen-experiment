import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import os
import uuid

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the carts table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS carts
    (cart_id TEXT PRIMARY KEY, item_id INTEGER, count INTEGER)
''')

# Commit the changes
conn.commit()

# Define a Pydantic model for the cart item
class CartItem(BaseModel):
    item_id: int
    count: int

# Define a Pydantic model for the cart
class Cart(BaseModel):
    cart_id: str
    items: List[CartItem]

# Define a Pydantic model for the add to cart request
class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

# Define a Pydantic model for the retrieve cart request
class RetrieveCartRequest(BaseModel):
    cart_id: str

# Create a new cart
@app.post("/create_cart")
async def create_cart():
    # Generate a new cart ID
    cart_id = str(uuid.uuid4())

    # Insert the new cart into the database
    cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (cart_id, None, None))
    conn.commit()

    # Return the new cart ID
    return {"cart_id": cart_id}

# Add an item to the cart
@app.post("/add_to_cart")
async def add_to_cart(request: AddToCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the item is already in the cart
    cursor.execute('SELECT * FROM carts WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
    if cursor.fetchone():
        # Update the count of the item
        cursor.execute('UPDATE carts SET count = count + ? WHERE cart_id = ? AND item_id = ?', (request.count, request.cart_id, request.item_id))
    else:
        # Insert the new item into the cart
        cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (request.cart_id, request.item_id, request.count))

    # Commit the changes
    conn.commit()

    # Remove items with a count of 0 or less
    cursor.execute('DELETE FROM carts WHERE count <= 0')
    conn.commit()

    # Return a success message
    return {"message": "Item added to cart"}

# Retrieve the cart
@app.post("/retrieve_cart")
async def retrieve_cart(request: RetrieveCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Cart not found")

    # Retrieve the items in the cart
    cursor.execute('SELECT item_id, count FROM carts WHERE cart_id = ? AND count > 0', (request.cart_id,))
    items = cursor.fetchall()

    # Create a list of cart items
    cart_items = []
    for item in items:
        cart_items.append({"item_id": item[0], "count": item[1]})

    # Return the cart items
    return {"items": cart_items}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)