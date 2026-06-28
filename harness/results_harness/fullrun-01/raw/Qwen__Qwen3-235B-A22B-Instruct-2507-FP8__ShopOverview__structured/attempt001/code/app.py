import os
import sqlite3
import csv
import io
from typing import Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext
from fastapi import FastAPI, Request, Response, Form, HTTPException, Depends, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, EmailStr
from jinja2 import Template
import jwt
from fastapi.responses import HTMLResponse

# Configuration
DATABASE = "db.sqlite3"
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key_for_dev")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBasic()

# Create FastAPI app
app = FastAPI(title="Merchant WebApp API", version="1.0.0")

# HTML Template for wares table
WARES_TABLE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Available Wares</title>
    <style>
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <h1>Available Wares</h1>
    <table>
        <thead>
            <tr>
                <th>Ware Name</th>
                <th>Description</th>
                <th>Price</th>
                <th>Merchant Email</th>
            </tr>
        </thead>
        <tbody>
            {% for ware in wares %}
            <tr>
                <td>{{ ware.name }}</td>
                <td>{{ ware.description }}</td>
                <td>{{ ware.price }}</td>
                <td>{{ ware.merchant_email }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""

template = Template(WARES_TABLE_TEMPLATE)

# Database setup
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create merchants table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)
    
    # Create wares table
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

# Helper functions
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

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

def get_current_merchant(token: str = None):
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    conn = get_db_connection()
    merchant = conn.execute("SELECT * FROM merchants WHERE email = ?", (email,)).fetchone()
    conn.close()
    
    if merchant is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return dict(merchant)

# Models
class MerchantRegister(BaseModel):
    email: EmailStr
    name: str
    password: str

# Routes
@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/merchants/register", status_code=201)
def register_merchant(merchant: MerchantRegister):
    conn = get_db_connection()
    
    # Check if merchant already exists
    existing_merchant = conn.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,)).fetchone()
    if existing_merchant:
        conn.close()
        raise HTTPException(status_code=400, detail="Merchant with this email already exists")
    
    # Hash password and store merchant
    hashed_password = get_password_hash(merchant.password)
    conn.execute(
        "INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
        (merchant.email, merchant.name, hashed_password)
    )
    conn.commit()
    conn.close()
    
    return {"message": "Merchant registered successfully"}

@app.post("/merchants/login")
def login_merchant(email: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    merchant = conn.execute("SELECT * FROM merchants WHERE email = ?", (email,)).fetchone()
    conn.close()
    
    if not merchant or not verify_password(password, merchant["password"]):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    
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
        max_age=1800,
        expires=1800,
        samesite="lax"
    )
    return response

@app.post("/merchants/upload-wares")
def upload_wares(request: Request, csv_data: dict):
    # Get token from cookie
    token = request.cookies.get("AUTH_COOKIE")
    merchant = get_current_merchant(token)
    
    csv_content = csv_data.get("csv", "")
    if not csv_content:
        raise HTTPException(status_code=400, detail="CSV data is required")
    
    # Parse CSV
    try:
        csv_file = io.StringIO(csv_content)
        csv_reader = csv.DictReader(csv_file)
        required_columns = {"name", "description", "price"}
        
        if not set(csv_reader.fieldnames) >= required_columns:
            raise HTTPException(status_code=400, detail="CSV must contain columns: name, description, price")
        
        conn = get_db_connection()
        merchant_id = merchant["id"]
        
        for row in csv_reader:
            name = row["name"].strip()
            description = row["description"].strip()
            try:
                price = float(row["price"])
                if price < 0:
                    raise ValueError("Price cannot be negative")
            except (ValueError, TypeError):
                conn.close()
                raise HTTPException(status_code=400, detail="Invalid price value in CSV")
            
            if not name or not description:
                conn.close()
                raise HTTPException(status_code=400, detail="Name and description cannot be empty")
            
            conn.execute(
                "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                (merchant_id, name, description, price)
            )
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        if 'conn' in locals():
            conn.close()
        raise HTTPException(status_code=400, detail=f"Invalid CSV format: {str(e)}")
    
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
def get_wares(request: Request, minPrice: Optional[float] = None, maxPrice: Optional[float] = None):
    # Get token from cookie
    token = request.cookies.get("AUTH_COOKIE")
    get_current_merchant(token)  # This will raise 401 if not authenticated
    
    conn = get_db_connection()
    
    # Build query
    query = """
        SELECT w.name, w.description, w.price, m.email as merchant_email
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
    
    wares = conn.execute(query, params).fetchall()
    conn.close()
    
    # Convert rows to dict
    wares_list = [dict(ware) for ware in wares]
    
    # Render HTML
    html_content = template.render(wares=wares_list)
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    init_db()
    uvicorn.run(app, host="0.0.0.0", port=5000)