import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import uvicorn

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the carts table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS carts (
        cart_id TEXT PRIMARY KEY,
        item_id INTEGER,
        count INTEGER
    )
''')

# Create the carts_index table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS carts_index (
        cart_id TEXT PRIMARY KEY
    )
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
    # Generate a new cart ID
    cart_id = os.urandom(16).hex()

    # Insert the new cart ID into the carts_index table
    cursor.execute('INSERT INTO carts_index (cart_id) VALUES (?)', (cart_id,))
    conn.commit()

    # Return the new cart ID
    return {"cart_id": cart_id}

# Add or remove items from the cart
@app.post("/add_to_cart")
async def add_to_cart(item: CartItem):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts_index WHERE cart_id = ?', (item.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Check if the item already exists in the cart
    cursor.execute('SELECT * FROM carts WHERE cart_id = ? AND item_id = ?', (item.cart_id, item.item_id))
    existing_item = cursor.fetchone()

    # If the item already exists, update its count
    if existing_item:
        new_count = existing_item[2] + item.count
        if new_count <= 0:
            # If the new count is less than or equal to 0, remove the item from the cart
            cursor.execute('DELETE FROM carts WHERE cart_id = ? AND item_id = ?', (item.cart_id, item.item_id))
        else:
            # Otherwise, update the item's count
            cursor.execute('UPDATE carts SET count = ? WHERE cart_id = ? AND item_id = ?', (new_count, item.cart_id, item.item_id))
    else:
        # If the item doesn't exist, add it to the cart
        cursor.execute('INSERT INTO carts (cart_id, item_id, count) VALUES (?, ?, ?)', (item.cart_id, item.item_id, item.count))

    # Commit the changes
    conn.commit()

    # Return a success response
    return {"message": "Item added or removed successfully"}

# Retrieve all items in the cart
@app.post("/retrieve_cart")
async def retrieve_cart(request: RetrieveCartRequest):
    # Check if the cart exists
    cursor.execute('SELECT * FROM carts_index WHERE cart_id = ?', (request.cart_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Retrieve all items in the cart
    cursor.execute('SELECT item_id, count FROM carts WHERE cart_id = ?', (request.cart_id,))
    items = cursor.fetchall()

    # Create a dictionary to store the items
    item_dict = {}

    # Iterate over the items and add them to the dictionary
    for item in items:
        item_dict[item[0]] = item[1]

    # Return the items in the cart
    return {"items": [{"item_id": key, "count": value} for key, value in item_dict.items()]}

# Run the application
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)