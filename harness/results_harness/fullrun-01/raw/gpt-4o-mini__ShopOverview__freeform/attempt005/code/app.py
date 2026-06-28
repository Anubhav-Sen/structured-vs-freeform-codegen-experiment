import os
import sqlite3
import csv
from fastapi import FastAPI, HTTPException, Depends, Cookie, Body
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from typing import Optional
import jwt
from datetime import datetime, timedelta

app = FastAPI()
DATABASE = 'db.sqlite3'
SECRET_KEY = os.getenv("APP_SECRET", "mysecret")

# Database setup
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS merchants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS wares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL,
                merchant_id INTEGER,
                FOREIGN KEY (merchant_id) REFERENCES merchants (id)
            )
        ''')
        conn.commit()

init_db()

# Models
class MerchantRegister(BaseModel):
    email: EmailStr
    name: str
    password: str

class MerchantLogin(BaseModel):
    email: EmailStr
    password: str

class WaresUpload(BaseModel):
    csv: str

# Authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_jwt_token(email: str):
    expiration = datetime.utcnow() + timedelta(days=1)
    token = jwt.encode({"sub": email, "exp": expiration}, SECRET_KEY, algorithm="HS256")
    return token

def verify_jwt_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# Endpoints
@app.post("/merchants/register", status_code=201)
async def register(merchant: MerchantRegister):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                           (merchant.email, merchant.name, merchant.password))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already registered")

@app.post("/merchants/login")
async def login(merchant: MerchantLogin):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM merchants WHERE email = ? AND password = ?",
                       (merchant.email, merchant.password))
        result = cursor.fetchone()
        if result:
            token = create_jwt_token(merchant.email)
            response = {"message": "Login successful"}
            response.set_cookie(key="AUTH_COOKIE", value=token, httponly=True)
            return response
        else:
            raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/merchants/upload-wares")
async def upload_wares(csv: WaresUpload, auth: str = Cookie(None)):
    email = verify_jwt_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        rows = csv.csv.strip().splitlines()
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM merchants WHERE email = ?", (email,))
            merchant_id = cursor.fetchone()[0]

            for row in csv.reader(rows):
                name, description, price = row
                cursor.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                               (name, description, float(price), merchant_id))
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

@app.get("/wares", response_class=HTMLResponse)
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, auth: str = Cookie(None)):
    email = verify_jwt_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    query = "SELECT w.name, w.description, w.price, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id"
    params = []
    if minPrice is not None:
        query += " WHERE w.price >= ?"
        params.append(minPrice)
    if maxPrice is not None:
        query += " AND w.price <= ?" if minPrice is not None else " WHERE w.price <= ?"
        params.append(maxPrice)

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        wares = cursor.fetchall()

    html_content = "<table><tr><th>Name</th><th>Description</th><th>Price</th><th>Merchant Email</th></tr>"
    for ware in wares:
        html_content += f"<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>"
    html_content += "</table>"
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)