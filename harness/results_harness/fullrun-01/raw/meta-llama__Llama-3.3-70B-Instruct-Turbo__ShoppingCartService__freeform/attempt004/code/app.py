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

# Define a model for the cart item
class CartItem(BaseModel):
    item_id: int
    count: int

# Define a model for the cart
class Cart(BaseModel):
    cart_id: str
    items: List[CartItem]

# Define a model for the add to cart request
class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

# Define a model for the retrieve cart request
class RetrieveCartRequest(BaseModel):
    cart_id: str

# Define a route for creating a new cart
@app.post("/create_cart")
async def create_cart():
    # Generate a new cart ID
    cart_id = str(uuid.uuid4())

    # Insert the new cart into the database
    cursor.execute('INSERT INTO carts (cart_id) VALUES (?)', (cart_id,))
    conn.commit()

    # Return the new cart ID
    return {"cart_id": cart_id}

# Define a route for adding to a cart
@app.post("/add_to_cart")
async def add_to_cart(request: AddToCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the item is already in the cart
    cursor.execute('SELECT * FROM cart_items WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
    if cursor.fetchone() is not None:
        # Update the count of the item
        cursor.execute('SELECT count FROM cart_items WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
        count = cursor.fetchone()[0] + request.count
        if count <= 0:
            # Remove the item from the cart if the count is 0 or less
            cursor.execute('DELETE FROM cart_items WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
        else:
            # Update the count of the item
            cursor.execute('UPDATE cart_items SET count = ? WHERE cart_id = ? AND item_id = ?', (count, request.cart_id, request.item_id))
    else:
        # Add the item to the cart
        cursor.execute('INSERT INTO cart_items (cart_id, item_id, count) VALUES (?, ?, ?)', (request.cart_id, request.item_id, request.count))

    # Commit the changes
    conn.commit()

    # Return a success response
    return {"message": "Item added to cart"}

# Define a route for retrieving a cart
@app.post("/retrieve_cart")
async def retrieve_cart(request: RetrieveCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Retrieve the items in the cart
    cursor.execute('SELECT item_id, count FROM cart_items WHERE cart_id = ? AND count > 0', (request.cart_id,))
    items = cursor.fetchall()

    # Return the items in the cart
    return {"items": [{"item_id": item[0], "count": item[1]} for item in items]}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)