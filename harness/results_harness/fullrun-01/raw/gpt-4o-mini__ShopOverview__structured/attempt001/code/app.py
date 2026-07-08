import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, EmailStr
from typing import Optional
from passlib.context import CryptContext
import jwt
from dotenv import load_dotenv

load_dotenv()

DATABASE = 'db.sqlite3'
APP_SECRET = os.getenv("APP_SECRET")
if APP_SECRET is None:
    raise ValueError("APP_SECRET environment variable not set")

app = FastAPI()
security = APIKeyCookie(name="AUTH_COOKIE")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database setup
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

# Helper functions
def create_token(email: str):
    return jwt.encode({"email": email}, APP_SECRET, algorithm="HS256")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def hash_password(password):
    return pwd_context.hash(password)

# Routes
@app.post("/merchants/register", status_code=201)
async def register(merchant: MerchantRegister):
    hashed_password = hash_password(merchant.password)
    try:
        with get_db_connection() as conn:
            conn.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                         (merchant.email, merchant.name, hashed_password))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")

@app.post("/merchants/login")
async def login(merchant: MerchantLogin, response: Response):
    with get_db_connection() as conn:
        row = conn.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,)).fetchone()
        if row is None or not verify_password(merchant.password, row['password']):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        token = create_token(merchant.email)
        response.set_cookie(key="AUTH_COOKIE", value=token)
        return {"message": "Login successful"}

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, auth: str = Depends(security)):
    if not auth:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    email = jwt.decode(auth, APP_SECRET, algorithms=["HS256"])['email']
    with get_db_connection() as conn:
        merchant = conn.execute("SELECT id FROM merchants WHERE email = ?", (email,)).fetchone()
        if merchant is None:
            raise HTTPException(status_code=401, detail="Unauthorized")
        
        # Process CSV
        lines = wares.csv.splitlines()
        for line in lines:
            name, description, price = line.split(',')
            conn.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                         (name, description, float(price), merchant['id']))
    return {"message": "Wares uploaded successfully"}

@app.get("/wares")
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, auth: str = Depends(security)):
    if not auth:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    email = jwt.decode(auth, APP_SECRET, algorithms=["HS256"])['email']
    with get_db_connection() as conn:
        query = "SELECT w.name, w.description, w.price, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id"
        filters = []
        if minPrice is not None:
            filters.append(f"w.price >= {minPrice}")
        if maxPrice is not None:
            filters.append(f"w.price <= {maxPrice}")
        
        if filters:
            query += " WHERE " + " AND ".join(filters)
        
        wares = conn.execute(query).fetchall()
    
    html_content = "<table><tr><th>Name</th><th>Description</th><th>Price</th><th>Merchant Email</th></tr>"
    for ware in wares:
        html_content += f"<tr><td>{ware['name']}</td><td>{ware['description']}</td><td>{ware['price']}</td><td>{ware['email']}</td></tr>"
    html_content += "</table>"
    
    return Response(content=html_content, media_type="text/html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)