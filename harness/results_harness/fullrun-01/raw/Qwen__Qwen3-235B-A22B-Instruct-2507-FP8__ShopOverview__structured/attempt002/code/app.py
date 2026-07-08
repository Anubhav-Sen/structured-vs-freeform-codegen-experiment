import os
import sqlite3
import csv
import io
from typing import Optional, List
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from fastapi import FastAPI, Request, Response, Form, HTTPException, Depends, Cookie
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

# Configuration
DATABASE = "db.sqlite3"
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key_for_dev")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# FastAPI app
app = FastAPI()

# Initialize database
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        # Merchants table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS merchants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password TEXT NOT NULL
            )
        """)
        # Wares table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                merchant_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY (merchant_id) REFERENCES merchants (id)
            )
        """)
        conn.commit()

# Helper functions
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

# Dependency to get current merchant from cookie
def get_current_merchant(auth_cookie: str = Cookie(None)) -> dict:
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")
    payload = decode_token(auth_cookie)
    if payload is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    email = payload.get("sub")
    if email is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, name FROM merchants WHERE email = ?", (email,))
        merchant = cursor.fetchone()
        if merchant is None:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return dict(merchant)

# Models
class MerchantRegister(BaseModel):
    email: str
    name: str
    password: str

# Routes
@app.post("/merchants/register", status_code=201)
def register_merchant(merchant: MerchantRegister):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        # Check if merchant already exists
        cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant.email,))
        if cursor.fetchone() is not None:
            raise HTTPException(status_code=400, detail="Email already registered")
        # Insert new merchant
        hashed_password = get_password_hash(merchant.password)
        cursor.execute(
            "INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
            (merchant.email, merchant.name, hashed_password)
        )
        conn.commit()
    return {"message": "Merchant registered successfully"}

@app.post("/merchants/login")
def login_merchant(email: str = Form(...), password: str = Form(...)):
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, password FROM merchants WHERE email = ?", (email,))
        merchant = cursor.fetchone()
        if merchant is None or not verify_password(password, merchant["password"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        # Create access token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": merchant["email"]}, expires_delta=access_token_expires
        )
        response = Response(content="Login successful", media_type="application/json", status_code=200)
        response.set_cookie(
            key="AUTH_COOKIE",
            value=access_token,
            httponly=True,
            max_age=access_token_expires.total_seconds(),
            samesite="lax"
        )
        return response

@app.post("/merchants/upload-wares")
def upload_wares(
    request: Request,
    csv_data: dict,
    current_merchant: dict = Depends(get_current_merchant)
):
    csv_str = csv_data.get("csv", "")
    if not csv_str:
        raise HTTPException(status_code=400, detail="CSV data is required")
    
    try:
        f = io.StringIO(csv_str)
        reader = csv.DictReader(f)
        required_columns = {"name", "description", "price"}
        if set(reader.fieldnames) != required_columns:
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            for row in reader:
                try:
                    price = float(row["price"])
                    cursor.execute(
                        "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                        (current_merchant["id"], row["name"], row["description"], price)
                    )
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid price in CSV")
            conn.commit()
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail="Invalid CSV format")
    
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    current_merchant: dict = Depends(get_current_merchant)
):
    query = """
        SELECT w.name, w.description, w.price, m.email
        FROM wares w
        JOIN merchants m ON w.merchant_id = m.id
        WHERE 1=1
    """
    params = []
    if minPrice is not None:
        query += " AND w.price >= ?"
        params.append(minPrice)
    if maxPrice is not None:
        query += " AND w.price <= ?"
        params.append(maxPrice)
    
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, params)
        wares = cursor.fetchall()
    
    # Generate HTML table
    html = """
    <html>
        <head>
            <title>Available Wares</title>
        </head>
        <body>
            <h1>Available Wares</h1>
            <table border="1" cellpadding="5">
                <thead>
                    <tr>
                        <th>Ware Name</th>
                        <th>Description</th>
                        <th>Price</th>
                        <th>Merchant Email</th>
                    </tr>
                </thead>
                <tbody>
    """
    for ware in wares:
        html += f"""
                    <tr>
                        <td>{ware['name']}</td>
                        <td>{ware['description']}</td>
                        <td>{ware['price']}</td>
                        <td>{ware['email']}</td>
                    </tr>
        """
    html += """
                </tbody>
            </table>
        </body>
    </html>
    """
    return HTMLResponse(content=html)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)