import os
import sqlite3
import jwt
from fastapi import FastAPI, HTTPException, Cookie, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
from email_validator import validate_email, EmailNotValidError
from passlib.context import CryptContext
from io import StringIO
import csv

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
    try:
        validate_email(merchant.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Email already exists")
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)", (merchant.email, merchant.name, hashed_password))
    conn.commit()
    return {"message": "Merchant registered successfully"}

# Login a merchant
@app.post("/merchants/login")
async def login_merchant(login: Login, response: Response):
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (login.email,))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not pwd_context.verify(login.password, merchant[2]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = jwt.encode({"email": login.email}, os.environ["APP_SECRET"], algorithm="HS256")
    response.set_cookie("AUTH_COOKIE", token, httponly=True)
    return {"message": "Login successful"}

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(upload_wares: UploadWares, auth_cookie: Optional[str] = Cookie(None)):
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        decoded_token = jwt.decode(auth_cookie, os.environ["APP_SECRET"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    merchant_email = decoded_token["email"]
    csv_reader = csv.reader(StringIO(upload_wares.csv))
    for row in csv_reader:
        if len(row) != 3:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        name, description, price = row
        try:
            price = float(price)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        cursor.execute("INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)", (name, description, price, merchant_email))
    conn.commit()
    return {"message": "Wares uploaded successfully"}

# Get wares
@app.get("/wares")
async def get_wares(min_price: Optional[float] = None, max_price: Optional[float] = None, auth_cookie: Optional[str] = Cookie(None)):
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        decoded_token = jwt.decode(auth_cookie, os.environ["APP_SECRET"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    query = "SELECT w.name, w.price, w.description, m.email FROM wares w JOIN merchants m ON w.merchant_email = m.email"
    conditions = []
    params = []
    if min_price:
        conditions.append("w.price >= ?")
        params.append(min_price)
    if max_price:
        conditions.append("w.price <= ?")
        params.append(max_price)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    cursor.execute(query, params)
    wares = cursor.fetchall()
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
            <td>{ware[0]}</td>
            <td>{ware[1]}</td>
            <td>{ware[2]}</td>
            <td>{ware[3]}</td>
        </tr>
        """
    html += """
    </table>
    """
    return HTMLResponse(content=html, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)