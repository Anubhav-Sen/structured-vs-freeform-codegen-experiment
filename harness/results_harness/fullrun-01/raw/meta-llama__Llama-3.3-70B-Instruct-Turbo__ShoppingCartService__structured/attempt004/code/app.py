import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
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

# Create the cart_items table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS cart_items
    (cart_id TEXT, item_id INTEGER, count INTEGER,
    PRIMARY KEY (cart_id, item_id),
    FOREIGN KEY (cart_id) REFERENCES carts (cart_id))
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

# Define a route to create a new cart
@app.post("/create_cart")
async def create_cart():
    # Generate a new cart ID
    cart_id = str(uuid.uuid4())

    # Insert the new cart into the database
    cursor.execute('INSERT INTO carts (cart_id) VALUES (?)', (cart_id,))
    conn.commit()

    # Return the new cart ID
    return {"cart_id": cart_id}

# Define a route to add an item to a cart
@app.post("/add_to_cart")
async def add_to_cart(cart_item: CartItem):
    # Get the cart ID from the request body
    cart_id = cart_item.cart_id

    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Get the current count of the item in the cart
    cursor.execute('SELECT count FROM cart_items WHERE cart_id = ? AND item_id = ?', (cart_id, cart_item.item_id))
    current_count = cursor.fetchone()

    # If the item is not in the cart, add it
    if current_count is None:
        cursor.execute('INSERT INTO cart_items (cart_id, item_id, count) VALUES (?, ?, ?)', (cart_id, cart_item.item_id, cart_item.count))
    # If the item is in the cart, update its count
    else:
        new_count = current_count[0] + cart_item.count
        # If the new count is 0 or less, remove the item from the cart
        if new_count <= 0:
            cursor.execute('DELETE FROM cart_items WHERE cart_id = ? AND item_id = ?', (cart_id, cart_item.item_id))
        # If the new count is greater than 0, update the item's count
        else:
            cursor.execute('UPDATE cart_items SET count = ? WHERE cart_id = ? AND item_id = ?', (new_count, cart_id, cart_item.item_id))

    # Commit the changes
    conn.commit()

    # Return a success response
    return {"message": "Item added or removed successfully"}

# Define a route to retrieve the items in a cart
@app.post("/retrieve_cart")
async def retrieve_cart(cart_id: str):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Get the items in the cart
    cursor.execute('SELECT item_id, count FROM cart_items WHERE cart_id = ?', (cart_id,))
    items = cursor.fetchall()

    # Create a list of cart items
    cart_items = []
    for item in items:
        cart_items.append({"item_id": item[0], "count": item[1]})

    # Return the items in the cart
    return {"items": cart_items}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)