import sqlite3
import jwt
import os
from fastapi import FastAPI, HTTPException, Response, Cookie, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from typing import Optional
from email_validator import validate_email, EmailNotValidError
from passlib.context import CryptContext
from starlette.responses import HTMLResponse

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        id INTEGER PRIMARY KEY,
        email TEXT UNIQUE,
        name TEXT,
        password TEXT
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY,
        name TEXT,
        description TEXT,
        price REAL,
        merchant_id INTEGER,
        FOREIGN KEY (merchant_id) REFERENCES merchants (id)
    )
''')

conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the secret key
secret_key = os.environ.get('APP_SECRET')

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

# Define the CSV model
class CSV(BaseModel):
    csv: str

# Define the authentication dependency
async def get_current_merchant(token: str = Cookie(None)):
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
        cursor.execute("SELECT * FROM merchants WHERE email = ?", (payload['email'],))
        merchant = cursor.fetchone()
        if not merchant:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return merchant
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")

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
async def login_merchant(login: Login):
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (login.email,))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not pwd_context.verify(login.password, merchant[3]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    payload = {"email": merchant[1]}
    token = jwt.encode(payload, secret_key, algorithm="HS256")
    return Response(content={"message": "Login successful"}, media_type="application/json", headers={"Set-Cookie": f"AUTH_COOKIE={token}"})

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(csv: CSV, current_merchant: tuple = Depends(get_current_merchant)):
    wares = csv.csv.splitlines()
    for ware in wares:
        try:
            name, description, price = ware.split(',')
            price = float(price)
            cursor.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)", (name, description, price, current_merchant[0]))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
    conn.commit()
    return {"message": "Wares uploaded successfully"}

# Get wares
@app.get("/wares")
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, current_merchant: tuple = Depends(get_current_merchant)):
    query = "SELECT w.name, w.price, w.description, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id"
    params = []
    conditions = []
    if minPrice:
        conditions.append("w.price >= ?")
        params.append(minPrice)
    if maxPrice:
        conditions.append("w.price <= ?")
        params.append(maxPrice)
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
            <th>Merchant</th>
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
    return HTMLResponse(content=html, media_type="text/html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)