import os
import sqlite3
import csv
from fastapi import FastAPI, HTTPException, Depends, Cookie, Body
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

app = FastAPI()
DATABASE = 'db.sqlite3'
SECRET_KEY = os.getenv("APP_SECRET", "mysecret")  # Default secret for testing
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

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

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def get_current_merchant(token: str = Cookie(None)):
    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

# Endpoints
@app.post("/merchants/register", status_code=201)
async def register(merchant: MerchantRegister):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            hashed_password = get_password_hash(merchant.password)
            cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                           (merchant.email, merchant.name, hashed_password))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already registered")

@app.post("/merchants/login")
async def login(merchant: MerchantLogin):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,))
        db_merchant = cursor.fetchone()
        if db_merchant is None or not verify_password(merchant.password, db_merchant[3]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        token = create_access_token(data={"sub": db_merchant[1]})
        response = {"message": "Login successful"}
        return response

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, current_merchant: dict = Depends(get_current_merchant)):
    merchant_email = current_merchant["sub"]
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        merchant_id = cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant_email,)).fetchone()[0]
        
        try:
            csv_reader = csv.reader(wares.csv.splitlines())
            for row in csv_reader:
                if len(row) != 3:
                    raise HTTPException(status_code=400, detail="Invalid CSV format")
                name, description, price = row
                cursor.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                               (name, description, float(price), merchant_id))
            conn.commit()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid CSV format")

@app.get("/wares", response_class=HTMLResponse)
async def get_wares(minPrice: float = None, maxPrice: float = None, current_merchant: dict = Depends(get_current_merchant)):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        query = "SELECT w.name, w.description, w.price, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id"
        filters = []
        if minPrice is not None:
            filters.append(f"w.price >= {minPrice}")
        if maxPrice is not None:
            filters.append(f"w.price <= {maxPrice}")
        if filters:
            query += " WHERE " + " AND ".join(filters)
        
        cursor.execute(query)
        wares = cursor.fetchall()
        
        html_content = "<table><tr><th>Name</th><th>Description</th><th>Price</th><th>Merchant Email</th></tr>"
        for ware in wares:
            html_content += f"<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>"
        html_content += "</table>"
        
        return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)