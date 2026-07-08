import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Cookie
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from typing import Optional
import csv
import io
import jwt
from passlib.context import CryptContext

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

# Database setup
DATABASE = "db.sqlite3"

# Create tables if they don't exist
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

# FastAPI app
app = FastAPI()

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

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

def verify_token(token: str):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        return payload["email"]
    except jwt.PyJWTError:
        return None

# API Endpoints
@app.post("/merchants/register")
async def register(merchant: MerchantRegister):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        hashed_password = pwd_context.hash(merchant.password)
        try:
            cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                           (merchant.email, merchant.name, hashed_password))
            conn.commit()
            return {"message": "Merchant registered successfully."}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already registered.")

@app.post("/merchants/login")
async def login(merchant: MerchantLogin):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM merchants WHERE email = ?", (merchant.email,))
        row = cursor.fetchone()
        if row and pwd_context.verify(merchant.password, row[0]):
            token = create_token(merchant.email)
            response = {"message": "Login successful"}
            response.set_cookie(key="AUTH_COOKIE", value=token)
            return response
        else:
            raise HTTPException(status_code=401, detail="Invalid email or password.")

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, auth: str = Cookie(None)):
    email = verify_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized access.")
    
    try:
        csv_file = io.StringIO(wares.csv)
        reader = csv.DictReader(csv_file)
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM merchants WHERE email = ?", (email,))
            merchant_id = cursor.fetchone()[0]
            for row in reader:
                cursor.execute("INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                               (row['name'], row['description'], float(row['price']), merchant_id))
            conn.commit()
        return {"message": "Wares uploaded successfully."}
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid CSV format.")

@app.get("/wares", response_class=HTMLResponse)
async def get_wares(minPrice: Optional[float] = None, maxPrice: Optional[float] = None, auth: str = Cookie(None)):
    email = verify_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized access.")
    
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

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)