import os
import sqlite3
import csv
from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

# Database setup
DATABASE = 'db.sqlite3'

# FastAPI app initialization
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS merchants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password TEXT NOT NULL
            )
        ''')
        conn.execute('''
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

# Pydantic models
class MerchantRegister(BaseModel):
    email: EmailStr
    name: str
    password: str

class MerchantLogin(BaseModel):
    email: EmailStr
    password: str

class WaresUpload(BaseModel):
    csv: str

# Helper functions
def create_jwt_token(email: str):
    expiration = datetime.utcnow() + timedelta(days=1)
    token = jwt.encode({"sub": email, "exp": expiration}, APP_SECRET, algorithm="HS256")
    return token

def verify_jwt_token(token: str):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# API endpoints
@app.post("/merchants/register", status_code=201)
async def register(merchant: MerchantRegister):
    hashed_password = pwd_context.hash(merchant.password)
    try:
        with get_db_connection() as conn:
            conn.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                         (merchant.email, merchant.name, hashed_password))
            conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    return {"message": "Merchant registered successfully"}

@app.post("/merchants/login")
async def login(merchant: MerchantLogin, response: Response):
    with get_db_connection() as conn:
        row = conn.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,)).fetchone()
        if row and pwd_context.verify(merchant.password, row['password']):
            token = create_jwt_token(merchant.email)
            response.set_cookie(key="AUTH_COOKIE", value=token, httponly=True)
            return {"message": "Login successful"}
        else:
            raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, request: Request):
    token = request.cookies.get("AUTH_COOKIE")
    email = verify_jwt_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        csv_reader = csv.reader(wares.csv.splitlines())
        with get_db_connection() as conn:
            merchant_id = conn.execute("SELECT id FROM merchants WHERE email = ?", (email,)).fetchone()['id']
            for row in csv_reader:
                if len(row) != 3:
                    raise HTTPException(status_code=400, detail="Invalid CSV format")
                name, description, price = row
                conn.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                             (name, description, float(price), merchant_id))
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
async def get_wares(minPrice: float = None, maxPrice: float = None, request: Request):
    token = request.cookies.get("AUTH_COOKIE")
    email = verify_jwt_token(token)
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

    with get_db_connection() as conn:
        wares = conn.execute(query, params).fetchall()

    html_content = "<table><tr><th>Name</th><th>Description</th><th>Price</th><th>Merchant Email</th></tr>"
    for ware in wares:
        html_content += f"<tr><td>{ware['name']}</td><td>{ware['description']}</td><td>{ware['price']}</td><td>{ware['email']}</td></tr>"
    html_content += "</table>"
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)