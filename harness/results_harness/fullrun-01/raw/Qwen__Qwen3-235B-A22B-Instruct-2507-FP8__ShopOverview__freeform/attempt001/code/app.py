import os
import sqlite3
import csv
import io
from typing import Optional
from fastapi import FastAPI, Request, Response, Form, HTTPException, Depends, Cookie, Body
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import jwt
from passlib.context import CryptContext
import secrets

# Environment and security
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key_for_development")
ALGORITHM = "HS256"
AUTH_COOKIE_NAME = "AUTH_COOKIE"

# Initialize FastAPI app
app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database setup
def init_db():
    conn = sqlite3.connect("db.sqlite3")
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
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            merchant_id INTEGER NOT NULL,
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

# Authentication helpers
def create_access_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str = Cookie(None)):
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Unauthorized")

# Ensure templates directory exists and create a simple template
import os
if not os.path.exists("templates"):
    os.makedirs("templates")

# Create a basic HTML template for the wares page
with open("templates/wares.html", "w") as f:
    f.write("""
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
                <th>Price</th>
                <th>Description</th>
                <th>Merchant Email</th>
            </tr>
        </thead>
        <tbody>
            {% for ware in wares %}
            <tr>
                <td>{{ ware.name }}</td>
                <td>{{ ware.price }}</td>
                <td>{{ ware.description }}</td>
                <td>{{ ware.merchant_email }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
    """)

# API Endpoints
@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/merchants/register", status_code=201)
def register_merchant(merchant: MerchantRegister):
    if not merchant.email or not merchant.name or not merchant.password:
        raise HTTPException(status_code=400, detail="All fields are required")
    
    db = get_db()
    cursor = db.cursor()
    
    # Check if merchant already exists
    cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant.email,))
    if cursor.fetchone():
        db.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password and insert merchant
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute(
        "INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
        (merchant.email, merchant.name, hashed_password)
    )
    db.commit()
    db.close()
    
    return {"message": "Merchant registered successfully"}

@app.post("/merchants/login")
def login_merchant(merchant: MerchantLogin, response: Response):
    if not merchant.email or not merchant.password:
        raise HTTPException(status_code=400, detail="Email and password are required")
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id, password FROM merchants WHERE email = ?", (merchant.email,))
    row = cursor.fetchone()
    db.close()
    
    if row is None or not pwd_context.verify(merchant.password, row["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Create token (using merchant id as subject)
    token = create_access_token({"sub": str(row["id"]), "email": merchant.email})
    
    # Set cookie
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        max_age=3600,
        path="/",
        secure=False,  # Set to True in production with HTTPS
        samesite="lax"
    )
    
    return {"message": "Login successful"}

@app.post("/merchants/upload-wares")
def upload_wares(
    upload: UploadWares,
    token: str = Cookie(None)
):
    payload = verify_token(token)
    merchant_id = payload.get("sub")
    
    if not upload.csv.strip():
        raise HTTPException(status_code=400, detail="CSV data is required")
    
    # Parse CSV
    try:
        csv_data = io.StringIO(upload.csv)
        reader = csv.DictReader(csv_data)
        required_columns = ["name", "description", "price"]
        if not all(col in reader.fieldnames for col in required_columns):
            raise HTTPException(status_code=400, detail="CSV must have columns: name, description, price")
        
        wares = []
        for row in reader:
            try:
                price = float(row["price"])
                if price < 0:
                    raise ValueError("Price cannot be negative")
                wares.append((row["name"], row["description"], price, merchant_id))
            except (ValueError, KeyError) as e:
                raise HTTPException(status_code=400, detail=f"Invalid data in CSV: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid CSV format: {str(e)}")
    
    # Save to database
    db = get_db()
    cursor = db.cursor()
    cursor.executemany(
        "INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
        wares
    )
    db.commit()
    db.close()
    
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    token: str = Cookie(None)
):
    verify_token(token)
    
    db = get_db()
    cursor = db.cursor()
    
    # Base query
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
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    db.close()
    
    wares = [dict(row) for row in rows]
    
    return templates.TemplateResponse("wares.html", {"request": request, "wares": wares})

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)