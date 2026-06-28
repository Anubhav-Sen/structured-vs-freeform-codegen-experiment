import os
import sqlite3
import csv
import io
import jwt
from fastapi import FastAPI, Request, Response, HTTPException, status, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
import hashlib

# Initialize FastAPI app
app = FastAPI()

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create merchants table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL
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

# Models
class RegisterModel(BaseModel):
    email: str
    name: str
    password: str

class LoginModel(BaseModel):
    email: str
    password: str

class UploadWaresModel(BaseModel):
    csv: str

# Helper to hash password
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# JWT helpers
def create_jwt_token(merchant_id: int) -> str:
    secret = os.getenv("APP_SECRET", "default_secret")
    return jwt.encode({"merchant_id": merchant_id}, secret, algorithm="HS256")

def decode_jwt_token(token: str) -> Optional[int]:
    secret = os.getenv("APP_SECRET", "default_secret")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload.get("merchant_id")
    except jwt.PyJWTError:
        return None

# Dependency to get current merchant from cookie
def get_current_merchant(request: Request):
    auth_cookie = request.cookies.get("AUTH_COOKIE")
    if not auth_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    merchant_id = decode_jwt_token(auth_cookie)
    if not merchant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return merchant_id

# Routes
@app.post("/merchants/register", status_code=status.HTTP_201_CREATED)
def register(merchant: RegisterModel):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        
        password_hash = hash_password(merchant.password)
        cursor.execute(
            "INSERT INTO merchants (email, name, password_hash) VALUES (?, ?, ?)",
            (merchant.email, merchant.name, password_hash)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid input")
    finally:
        conn.close()
    return

@app.post("/merchants/login")
def login(merchant: LoginModel, response: Response):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, password_hash FROM merchants WHERE email = ?",
        (merchant.email,)
    )
    row = cursor.fetchone()
    conn.close()
    
    if not row or row[1] != hash_password(merchant.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Invalid email or password"}
        )
    
    merchant_id = row[0]
    token = create_jwt_token(merchant_id)
    
    response.set_cookie(
        key="AUTH_COOKIE",
        value=token,
        httponly=True,
        max_age=3600,
        samesite="lax"
    )
    return {"message": "Login successful"}

@app.post("/merchants/upload-wares")
def upload_wares(upload: UploadWaresModel, merchant_id: int = Depends(get_current_merchant)):
    try:
        csv_data = io.StringIO(upload.csv)
        reader = csv.reader(csv_data)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV format")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        for row in reader:
            if len(row) != 3:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV must have name, description, price")
            name, description, price_str = row
            try:
                price = float(price_str)
            except ValueError:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Price must be a number")
            cursor.execute(
                "INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)",
                (name, description, price, merchant_id)
            )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV data")
    finally:
        conn.close()
    
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    merchant_id: int = Depends(get_current_merchant)
):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Base query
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
    rows = cursor.fetchall()
    conn.close()
    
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
                        <th>Name</th>
                        <th>Price</th>
                        <th>Description</th>
                        <th>Merchant Email</th>
                    </tr>
                </thead>
                <tbody>
    """
    for row in rows:
        name, description, price, email = row
        html += f"""
                    <tr>
                        <td>{name}</td>
                        <td>{price}</td>
                        <td>{description}</td>
                        <td>{email}</td>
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
def on_startup():
    init_db()

# Run the app with uvicorn if this file is executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)