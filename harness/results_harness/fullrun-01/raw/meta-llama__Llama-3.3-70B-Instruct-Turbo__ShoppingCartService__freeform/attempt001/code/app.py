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

# Define a Pydantic model for the create cart request
class CreateCartRequest(BaseModel):
    pass

# Define a Pydantic model for the add to cart request
class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

# Define a Pydantic model for the retrieve cart request
class RetrieveCartRequest(BaseModel):
    cart_id: str

# Define the endpoint to create a new cart
@app.post("/create_cart", status_code=201, response_model=Cart)
async def create_cart(request: CreateCartRequest):
    # Generate a unique cart ID
    cart_id = str(uuid.uuid4())

    # Insert the new cart into the database
    cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (cart_id, None, None))
    conn.commit()

    # Return the cart ID
    return {"cart_id": cart_id}

# Define the endpoint to add or remove items from a cart
@app.post("/add_to_cart", status_code=200)
async def add_to_cart(request: AddToCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the count is valid
    if request.count == 0:
        raise HTTPException(status_code=400, detail="Invalid count")

    # Check if the item already exists in the cart
    cursor.execute('SELECT * FROM carts WHERE cart_id = ? AND item_id = ?', (request.cart_id, request.item_id))
    if cursor.fetchone() is not None:
        # Update the count of the item
        cursor.execute('UPDATE carts SET count = count + ? WHERE cart_id = ? AND item_id = ?', (request.count, request.cart_id, request.item_id))
    else:
        # Insert the new item into the cart
        cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (request.cart_id, request.item_id, request.count))

    # Commit the changes
    conn.commit()

    # Return a success response
    return {"message": "Item added to cart"}

# Define the endpoint to retrieve the contents of a cart
@app.post("/retrieve_cart", status_code=200, response_model=Cart)
async def retrieve_cart(request: RetrieveCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Retrieve the items in the cart
    cursor.execute('SELECT item_id, count FROM carts WHERE cart_id = ? AND item_id IS NOT NULL', (request.cart_id,))
    items = cursor.fetchall()

    # Create a list of cart items
    cart_items = [{"item_id": item[0], "count": item[1]} for item in items]

    # Return the cart contents
    return {"cart_id": request.cart_id, "items": cart_items}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)