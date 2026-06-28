import sqlite3
import jwt
import os
from fastapi import FastAPI, HTTPException, Cookie, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
from passlib.context import CryptContext

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants
    (email TEXT PRIMARY KEY, name TEXT, password TEXT)
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares
    (id INTEGER PRIMARY KEY, name TEXT, description TEXT, price REAL, merchant_email TEXT)
''')
conn.commit()

# Initialize the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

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
    # Check if the email already exists
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (merchant.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Email already exists")
    
    # Hash the password
    hashed_password = pwd_context.hash(merchant.password)
    
    # Insert the merchant into the database
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', 
                   (merchant.email, merchant.name, hashed_password))
    conn.commit()
    
    return {"message": "Merchant registered successfully"}

# Login a merchant
@app.post("/merchants/login")
async def login_merchant(login: Login, response: Response):
    # Check if the email exists
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (login.email,))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify the password
    if not pwd_context.verify(login.password, merchant[2]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Generate a JWT token
    token = jwt.encode({"email": login.email}, os.environ.get("APP_SECRET"), algorithm="HS256")
    
    # Set the auth cookie
    response.set_cookie("AUTH_COOKIE", token, httponly=True)
    
    return {"message": "Login successful"}

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(upload_wares: UploadWares, auth_cookie: str = Cookie(None)):
    # Check if the auth cookie is present
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, os.environ.get("APP_SECRET"), algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Parse the CSV string
    wares = [row.split(',') for row in upload_wares.csv.split('\n')]
    
    # Insert the wares into the database
    for ware in wares:
        if len(ware) != 3:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        cursor.execute('INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)', 
                       (ware[0], ware[1], float(ware[2]), token["email"]))
    conn.commit()
    
    return {"message": "Wares uploaded successfully"}

# Get wares
@app.get("/wares")
async def get_wares(min_price: Optional[float] = None, max_price: Optional[float] = None, auth_cookie: str = Cookie(None)):
    # Check if the auth cookie is present
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, os.environ.get("APP_SECRET"), algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Query the wares from the database
    query = 'SELECT name, price, description, merchant_email FROM wares'
    params = []
    if min_price:
        query += ' WHERE price >= ?'
        params.append(min_price)
    if max_price:
        if min_price:
            query += ' AND price <= ?'
        else:
            query += ' WHERE price <= ?'
        params.append(max_price)
    cursor.execute(query, params)
    wares = cursor.fetchall()
    
    # Render the wares as an HTML table
    html = '<table><tr><th>Name</th><th>Price</th><th>Description</th><th>Merchant Email</th></tr>'
    for ware in wares:
        html += f'<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>'
    html += '</table>'
    
    return HTMLResponse(content=html, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)