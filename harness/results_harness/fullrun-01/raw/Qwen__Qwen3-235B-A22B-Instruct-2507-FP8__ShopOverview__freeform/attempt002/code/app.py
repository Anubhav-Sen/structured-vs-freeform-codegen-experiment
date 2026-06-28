import os
import sqlite3
import csv
import io
from typing import Optional
from fastapi import FastAPI, Request, Response, Form, HTTPException, status, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta

# Environment and setup
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key_for_dev")
ALGORITHM = "HS256"
COOKIE_NAME = "AUTH_COOKIE"

# Initialize FastAPI app
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Initialize database
def init_db():
    conn = sqlite3.connect("db.sqlite3")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wares (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_id INTEGER,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (merchant_id) REFERENCES merchants (id)
        )
    """)
    conn.commit()
    conn.close()

# Helper to get database connection
def get_db():
    conn = sqlite3.connect("db.sqlite3")
    conn.row_factory = sqlite3.Row
    return conn

# Models
class MerchantRegister(BaseModel):
    email: str
    name: str
    password: str

class MerchantLogin(BaseModel):
    email: str
    password: str

class UploadWares(BaseModel):
    csv: str

# Utility to verify password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Utility to hash password
def get_password_hash(password):
    return pwd_context.hash(password)

# Create JWT token
def create_jwt_token(merchant_id: int):
    expire = datetime.utcnow() + timedelta(hours=24)
    to_encode = {"exp": expire, "sub": str(merchant_id)}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Decode JWT token
def decode_jwt_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# Dependency to get current merchant from cookie
def get_current_merchant(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    merchant_id = decode_jwt_token(token)
    if not merchant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, name FROM merchants WHERE id = ?", (merchant_id,))
    merchant = cursor.fetchone()
    conn.close()
    if not merchant:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return dict(merchant)

# Endpoint 1: Register merchant
@app.post("/merchants/register", status_code=201)
def register_merchant(merchant: MerchantRegister):
    if not merchant.email or not merchant.name or not merchant.password:
        raise HTTPException(status_code=400, detail="All fields are required")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Email already registered")
        
        hashed_password = get_password_hash(merchant.password)
        cursor.execute(
            "INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
            (merchant.email, merchant.name, hashed_password)
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Registration failed")
    finally:
        conn.close()
    
    return {"message": "Merchant registered successfully"}

# Endpoint 2: Login merchant
@app.post("/merchants/login")
def login_merchant(merchant: MerchantLogin, response: Response):
    if not merchant.email or not merchant.password:
        raise HTTPException(status_code=400, detail="Email and password are required")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, password FROM merchants WHERE email = ?", (merchant.email,))
    db_merchant = cursor.fetchone()
    conn.close()
    
    if not db_merchant or not verify_password(merchant.password, db_merchant["password"]):
        raise HTTPException(
            status_code=401,
            detail={"error": "Invalid email or password"}
        )
    
    token = create_jwt_token(db_merchant["id"])
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        max_age=3600*24,
        samesite="lax"
    )
    return {"message": "Login successful"}

# Endpoint 3: Upload wares (CSV)
@app.post("/merchants/upload-wares")
def upload_wares(upload: UploadWares, current_merchant: dict = Depends(get_current_merchant)):
    if not upload.csv.strip():
        raise HTTPException(status_code=400, detail="CSV data is required")
    
    try:
        csv_reader = csv.DictReader(io.StringIO(upload.csv))
        expected_columns = {"name", "description", "price"}
        if set(csv_reader.fieldnames) != expected_columns:
            raise HTTPException(status_code=400, detail="CSV must have columns: name, description, price")
        
        conn = get_db()
        cursor = conn.cursor()
        for row in csv_reader:
            try:
                name = row["name"].strip()
                description = row["description"].strip()
                price = float(row["price"])
                if not name or not description or price < 0:
                    raise ValueError("Invalid row")
                cursor.execute(
                    "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                    (current_merchant["id"], name, description, price)
                )
            except (ValueError, KeyError):
                conn.rollback()
                conn.close()
                raise HTTPException(status_code=400, detail="Invalid CSV data")
        conn.commit()
        conn.close()
    except csv.Error:
        raise HTTPException(status_code=400, detail="Invalid CSV format")
    
    return {"message": "Wares uploaded successfully"}

# Endpoint 4: List wares (HTML table)
@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    current_merchant: dict = Depends(get_current_merchant)
):
    conn = get_db()
    cursor = conn.cursor()
    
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
    
    cursor.execute(query, params)
    wares = cursor.fetchall()
    conn.close()
    
    # Generate HTML table
    html = """
    <html>
        <head><title>Available Wares</title></head>
        <body>
            <h1>Available Wares</h1>
            <table border="1" cellpadding="5">
                <tr>
                    <th>Name</th>
                    <th>Price</th>
                    <th>Description</th>
                    <th>Merchant Email</th>
                </tr>
    """
    for ware in wares:
        html += f"""
                <tr>
                    <td>{ware['name']}</td>
                    <td>{ware['price']:.2f}</td>
                    <td>{ware['description']}</td>
                    <td>{ware['email']}</td>
                </tr>
        """
    html += """
            </table>
        </body>
    </html>
    """
    return HTMLResponse(content=html)

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()

# Run with uvicorn if executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)