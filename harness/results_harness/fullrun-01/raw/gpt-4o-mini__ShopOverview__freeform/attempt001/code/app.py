from fastapi import FastAPI, HTTPException, Depends, Cookie
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import sqlite3
import os
import csv
import jwt
from datetime import datetime, timedelta

app = FastAPI()

DATABASE = 'db.sqlite3'
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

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

class MerchantRegister(BaseModel):
    email: EmailStr
    name: str
    password: str

class MerchantLogin(BaseModel):
    email: EmailStr
    password: str

class WaresUpload(BaseModel):
    csv: str

class Ware(BaseModel):
    name: str
    description: str
    price: float
    merchant_email: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_token(email: str):
    expiration = datetime.utcnow() + timedelta(days=1)
    token = jwt.encode({"sub": email, "exp": expiration}, APP_SECRET, algorithm="HS256")
    return token

def verify_token(token: str):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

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
        cursor.execute("SELECT * FROM merchants WHERE email = ? AND password = ?",
                       (merchant.email, merchant.password))
        user = cursor.fetchone()
        if user:
            token = create_token(user[1])
            response = {"message": "Login successful"}
            response.set_cookie(key="AUTH_COOKIE", value=token)
            return response
        else:
            raise HTTPException(status_code=401, detail={"error": "Invalid email or password"})

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, auth: str = Cookie(None)):
    email = verify_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        csv_reader = csv.reader(wares.csv.splitlines())
        next(csv_reader)  # Skip header
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM merchants WHERE email = ?", (email,))
            merchant_id = cursor.fetchone()
            if not merchant_id:
                raise HTTPException(status_code=401, detail="Unauthorized")

            for row in csv_reader:
                if len(row) != 3:
                    raise HTTPException(status_code=400, detail="Invalid CSV format")
                name, description, price = row
                cursor.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                               (name, description, float(price), merchant_id[0]))
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

@app.get("/wares", response_model=List[Ware])
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, auth: str = Cookie(None)):
    email = verify_token(auth)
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
        rows = cursor.fetchall()
        return [Ware(name=row[0], description=row[1], price=row[2], merchant_email=row[3]) for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)