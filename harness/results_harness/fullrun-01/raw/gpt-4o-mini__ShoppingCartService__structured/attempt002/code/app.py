from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import os

app = FastAPI()

DATABASE = 'db.sqlite3'

# Create a connection to the SQLite database
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Create the cart table if it doesn't exist
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS carts (
                cart_id TEXT PRIMARY KEY
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS cart_items (
                cart_id TEXT,
                item_id INTEGER,
                count INTEGER,
                PRIMARY KEY (cart_id, item_id),
                FOREIGN KEY (cart_id) REFERENCES carts (cart_id)
            )
        ''')
    print("Database initialized.")

# Initialize the database
init_db()

class CreateCartResponse(BaseModel):
    cart_id: str

class AddToCartRequest(BaseModel):
    cart_id: str
    item_id: int
    count: int

class RetrieveCartRequest(BaseModel):
    cart_id: str

class CartItem(BaseModel):
    item_id: int
    count: int

class RetrieveCartResponse(BaseModel):
    items: list[CartItem]

@app.post("/create_cart", response_model=CreateCartResponse, status_code=201)
def create_cart():
    cart_id = os.urandom(16).hex()  # Generate a unique cart ID
    with get_db_connection() as conn:
        conn.execute('INSERT INTO carts (cart_id) VALUES (?)', (cart_id,))
    return CreateCartResponse(cart_id=cart_id)

@app.post("/add_to_cart", status_code=200)
def add_to_cart(request: AddToCartRequest):
    with get_db_connection() as conn:
        # Check if the cart exists
        cart = conn.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,)).fetchone()
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")

        # Update or insert the item count
        if request.count < 0:
            # Remove items
            conn.execute('''
                UPDATE cart_items SET count = count + ? WHERE cart_id = ? AND item_id = ?
            ''', (request.count, request.cart_id, request.item_id))
            conn.execute('DELETE FROM cart_items WHERE cart_id = ? AND item_id = ? AND count <= 0', (request.cart_id, request.item_id))
        else:
            # Add items
            conn.execute('''
                INSERT INTO cart_items (cart_id, item_id, count) VALUES (?, ?, ?)
                ON CONFLICT(cart_id, item_id) DO UPDATE SET count = count + ?
            ''', (request.cart_id, request.item_id, request.count, request.count))

@app.post("/retrieve_cart", response_model=RetrieveCartResponse)
def retrieve_cart(request: RetrieveCartRequest):
    with get_db_connection() as conn:
        # Check if the cart exists
        cart = conn.execute('SELECT * FROM carts WHERE cart_id = ?', (request.cart_id,)).fetchone()
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")

        items = conn.execute('SELECT item_id, count FROM cart_items WHERE cart_id = ?', (request.cart_id,)).fetchall()
        return RetrieveCartResponse(items=[CartItem(item_id=item['item_id'], count=item['count']) for item in items])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)