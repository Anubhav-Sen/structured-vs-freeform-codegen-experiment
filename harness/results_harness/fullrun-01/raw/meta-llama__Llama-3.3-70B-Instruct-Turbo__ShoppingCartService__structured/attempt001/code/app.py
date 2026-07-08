import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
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
    cart_id: str
    item_id: int
    count: int

# Define a Pydantic model for the retrieve cart request
class RetrieveCartRequest(BaseModel):
    cart_id: str

# Define a Pydantic model for the retrieve cart response
class RetrieveCartResponse(BaseModel):
    items: list

# Create a new shopping cart
@app.post("/create_cart")
async def create_cart():
    # Generate a unique cart ID
    cart_id = str(uuid.uuid4())

    # Insert the new cart into the database
    cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (cart_id, None, None))
    conn.commit()

    # Return the cart ID
    return {"cart_id": cart_id}

# Add or remove items from the cart
@app.post("/add_to_cart")
async def add_to_cart(item: CartItem):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts WHERE cart_id = ?', (item.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the item is already in the cart
    cursor.execute('SELECT * FROM carts WHERE cart_id = ? AND item_id = ?', (item.cart_id, item.item_id))
    existing_item = cursor.fetchone()

    # If the item is already in the cart, update its count
    if existing_item:
        new_count = existing_item[2] + item.count
        if new_count <= 0:
            # If the count is 0 or less, remove the item from the cart
            cursor.execute('DELETE FROM carts WHERE cart_id = ? AND item_id = ?', (item.cart_id, item.item_id))
        else:
            # Update the count
            cursor.execute('UPDATE carts SET count = ? WHERE cart_id = ? AND item_id = ?', (new_count, item.cart_id, item.item_id))
    else:
        # If the item is not in the cart, add it
        cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (item.cart_id, item.item_id, item.count))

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
    cursor.execute('SELECT item_id, count FROM carts WHERE cart_id = ?', (request.cart_id,))
    items = cursor.fetchall()

    # Create a list of items
    item_list = [{"item_id": item[0], "count": item[1]} for item in items]

    # Return the list of items
    return {"items": item_list}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)