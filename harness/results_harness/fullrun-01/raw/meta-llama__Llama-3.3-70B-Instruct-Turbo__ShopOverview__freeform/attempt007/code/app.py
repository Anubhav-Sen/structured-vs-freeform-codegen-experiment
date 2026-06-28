import sqlite3
import jwt
import uvicorn
from fastapi import FastAPI, HTTPException, Cookie, Body, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
import csv
import io
import os

# Create a new FastAPI application
app = FastAPI()

# Connect to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the merchants table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        email TEXT PRIMARY KEY,
        name TEXT,
        password TEXT
    )
''')

# Create the wares table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        price REAL,
        merchant_email TEXT
    )
''')

# Commit the changes
conn.commit()

# Define the merchant model
class Merchant(BaseModel):
    email: str
    name: str
    password: str

# Define the ware model
class Ware(BaseModel):
    name: str
    description: str
    price: float

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the upload wares model
class UploadWares(BaseModel):
    csv: str

# Register a new merchant
@app.post("/merchants/register", status_code=201)
async def register_merchant(merchant: Merchant):
    # Check if the merchant already exists
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (merchant.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Email already exists")

    # Insert the new merchant into the database
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, merchant.password))
    conn.commit()

# Login a merchant
@app.post("/merchants/login")
async def login_merchant(login: Login, response):
    # Check if the merchant exists and the password is correct
    cursor.execute('SELECT * FROM merchants WHERE email = ? AND password = ?', (login.email, login.password))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Generate a JWT token
    token = jwt.encode({'email': login.email}, os.environ.get('APP_SECRET'), algorithm='HS256')

    # Set the auth cookie
    response.set_cookie('auth', token)

    return {"message": "Login successful"}

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(upload_wares: UploadWares, auth: str = Cookie(None)):
    # Check if the auth cookie is present and valid
    if not auth:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        # Decode the JWT token
        token = jwt.decode(auth, os.environ.get('APP_SECRET'), algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Get the merchant email from the token
    merchant_email = token['email']

    # Parse the CSV string
    csv_string = io.StringIO(upload_wares.csv)
    reader = csv.reader(csv_string)

    # Insert the wares into the database
    for row in reader:
        cursor.execute('INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)', (row[0], row[1], float(row[2]), merchant_email))
    conn.commit()

    return {"message": "Wares uploaded successfully"}

# Get wares
@app.get("/wares")
async def get_wares(min_price: Optional[float] = Query(None), max_price: Optional[float] = Query(None), auth: str = Cookie(None)):
    # Check if the auth cookie is present and valid
    if not auth:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        # Decode the JWT token
        token = jwt.decode(auth, os.environ.get('APP_SECRET'), algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Get the merchant email from the token
    merchant_email = token['email']

    # Query the wares from the database
    cursor.execute('SELECT * FROM wares WHERE merchant_email = ?', (merchant_email,))
    wares = cursor.fetchall()

    # Filter the wares by price
    if min_price and max_price:
        wares = [ware for ware in wares if min_price <= ware[3] <= max_price]
    elif min_price:
        wares = [ware for ware in wares if ware[3] >= min_price]
    elif max_price:
        wares = [ware for ware in wares if ware[3] <= max_price]

    # Render the wares as an HTML table
    html = """
    <table>
        <tr>
            <th>Name</th>
            <th>Price</th>
            <th>Description</th>
            <th>Merchant Email</th>
        </tr>
    """
    for ware in wares:
        html += f"""
        <tr>
            <td>{ware[1]}</td>
            <td>{ware[3]}</td>
            <td>{ware[2]}</td>
            <td>{ware[4]}</td>
        </tr>
        """
    html += """
    </table>
    """

    return HTMLResponse(content=html, status_code=200)

# Run the application
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)