import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Cookie, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from email_validator import validate_email, EmailNotValidError
import jwt
import json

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

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the security scheme
security = HTTPBasic()

# Define the token model
class Token(BaseModel):
    access_token: str
    token_type: str

# Define the token data model
class TokenData(BaseModel):
    email: str | None = None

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

# Define the authenticate function
def authenticate(email: str, password: str):
    cursor.execute('SELECT password FROM merchants WHERE email = ?', (email,))
    stored_password = cursor.fetchone()
    if stored_password is None:
        return False
    return pwd_context.verify(password, stored_password[0])

# Define the get_current_merchant function
def get_current_merchant(token: str = Depends()):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode(token, APP_SECRET, algorithms=["HS256"])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (token_data.email,))
    merchant = cursor.fetchone()
    if merchant is None:
        raise credentials_exception
    return merchant

# Define the get_current_active_merchant function
def get_current_active_merchant(current_merchant: tuple = Depends(get_current_merchant)):
    return current_merchant

# Define the register merchant endpoint
@app.post("/merchants/register")
async def register_merchant(merchant: Merchant):
    try:
        validate_email(merchant.email)
    except EmailNotValidError as e:
        raise HTTPException(status_code=400, detail=str(e))
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, hashed_password))
    conn.commit()
    return Response(status_code=201)

# Define the login merchant endpoint
@app.post("/merchants/login")
async def login_merchant(login: Login):
    if not authenticate(login.email, login.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token_expires = 30 * 24 * 60 * 60
    access_token = encode({"sub": login.email}, APP_SECRET, algorithm="HS256")
    response = Response(status_code=200, content="Login successful")
    response.set_cookie("AUTH_COOKIE", access_token, max_age=access_token_expires)
    return response

# Define the upload wares endpoint
@app.post("/merchants/upload-wares")
async def upload_wares(csv: str, current_merchant: tuple = Depends(get_current_active_merchant)):
    try:
        wares = [row.split(',') for row in csv.split('\n')]
        for ware in wares:
            if len(ware) != 3:
                raise HTTPException(status_code=400, detail="Invalid CSV format")
            cursor.execute('INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)', (ware[0], ware[1], float(ware[2]), current_merchant[0]))
        conn.commit()
        return Response(status_code=200)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

# Define the get wares endpoint
@app.get("/wares")
async def get_wares(minPrice: float | None = None, maxPrice: float | None = None, auth_cookie: str = Cookie(None)):
    if auth_cookie is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        payload = decode(auth_cookie, APP_SECRET, algorithms=["HS256"])
        email: str = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (email,))
    merchant = cursor.fetchone()
    if merchant is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    query = 'SELECT w.name, w.price, w.description, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id'
    params = []
    conditions = []
    if minPrice is not None:
        conditions.append('w.price >= ?')
        params.append(minPrice)
    if maxPrice is not None:
        conditions.append('w.price <= ?')
        params.append(maxPrice)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    cursor.execute(query, params)
    wares = cursor.fetchall()
    html = '<table><tr><th>Name</th><th>Price</th><th>Description</th><th>Merchant</th></tr>'
    for ware in wares:
        html += f'<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>'
    html += '</table>'
    return Response(status_code=200, content=html, media_type='text/html')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)