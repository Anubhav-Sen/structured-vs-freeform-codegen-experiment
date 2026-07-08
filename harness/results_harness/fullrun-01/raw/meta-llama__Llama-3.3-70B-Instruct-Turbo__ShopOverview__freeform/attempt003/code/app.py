import os
import sqlite3
from fastapi import FastAPI, HTTPException, Cookie, Depends, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from typing import Optional
from datetime import datetime, timedelta

# Initialize the FastAPI application
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the merchants table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        id INTEGER PRIMARY KEY,
        email TEXT NOT NULL,
        name TEXT NOT NULL,
        password TEXT NOT NULL
    )
''')

# Create the wares table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        price REAL NOT NULL,
        merchant_id INTEGER NOT NULL,
        FOREIGN KEY (merchant_id) REFERENCES merchants (id)
    )
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the token expiration time
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Define the token algorithm
ALGORITHM = "HS256"

# Define the merchant model
class Merchant(BaseModel):
    email: str
    name: str
    password: str

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the wares model
class Wares(BaseModel):
    csv: str

# Define the token model
class Token(BaseModel):
    access_token: str
    token_type: str

# Define the token data model
class TokenData(BaseModel):
    email: Optional[str] = None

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
        payload = decode(token, APP_SECRET, algorithms=[ALGORITHM])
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

# Define the create_access_token function
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = encode(to_encode, APP_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

# Define the register endpoint
@app.post("/merchants/register", status_code=201)
async def register(merchant: Merchant):
    if not merchant.email or not merchant.name or not merchant.password:
        raise HTTPException(status_code=400, detail="Invalid input")
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, hashed_password))
    conn.commit()
    return {"message": "Merchant created successfully"}

# Define the login endpoint
@app.post("/merchants/login", status_code=200)
async def login(login: Login, response: Response):
    if not login.email or not login.password:
        raise HTTPException(status_code=400, detail="Invalid input")
    if not authenticate(login.email, login.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": login.email}, expires_delta=access_token_expires)
    response.set_cookie(
        "AUTH_COOKIE",
        value=access_token,
        httponly=True,
        samesite="strict",
    )
    return {"message": "Login successful"}

# Define the upload wares endpoint
@app.post("/merchants/upload-wares", status_code=200)
async def upload_wares(wares: Wares, token: str = Cookie(None)):
    if token is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        payload = decode(token, APP_SECRET, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (email,))
    merchant = cursor.fetchone()
    if merchant is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    csv_lines = wares.csv.splitlines()
    for line in csv_lines:
        values = line.split(',')
        if len(values) != 3:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        name, description, price = values
        cursor.execute('INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)', (name, description, price, merchant[0]))
    conn.commit()
    return {"message": "Wares uploaded successfully"}

# Define the get wares endpoint
@app.get("/wares", status_code=200, response_class=HTMLResponse)
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, token: str = Cookie(None)):
    if token is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        payload = decode(token, APP_SECRET, algorithms=[ALGORITHM])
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
    html = '<table><tr><th>Name</th><th>Price</th><th>Description</th><th>Merchant Email</th></tr>'
    for ware in wares:
        html += f'<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>'
    html += '</table>'
    return html

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)