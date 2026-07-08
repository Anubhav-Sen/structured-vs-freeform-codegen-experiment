import os
import sqlite3
import csv
import io
import jwt
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, Request, Response, HTTPException, status, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import passlib.hash as hash

app = FastAPI()

# Database setup
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create merchants table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    # Create wares table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wares (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (merchant_id) REFERENCES merchants (id)
        )
    ''')
    conn.commit()
    conn.close()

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

# Security
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key")
ALGORITHM = "HS256"
COOKIE_NAME = "AUTH_COOKIE"

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_merchant_id(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        merchant_id: int = payload.get("sub")
        if merchant_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized"
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    return merchant_id

# Routes
@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/merchants/register", status_code=201)
def register_merchant(merchant: MerchantRegister):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Check if merchant already exists
    cursor.execute("SELECT id FROM merchants WHERE email = ?", (merchant.email,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password and insert
    hashed_password = hash.bcrypt.hash(merchant.password)
    try:
        cursor.execute(
            "INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
            (merchant.email, merchant.name, hashed_password)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Registration failed")
    finally:
        conn.close()
    return Response(status_code=201)

@app.post("/merchants/login")
def login_merchant(merchant: MerchantLogin, response: Response):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, password FROM merchants WHERE email = ?", (merchant.email,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    
    merchant_id, hashed_password = row
    if not hash.bcrypt.verify(merchant.password, hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    
    # Create token
    access_token = create_access_token(data={"sub": str(merchant_id)})
    response.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,
        max_age=3600,
        expires=3600,
        samesite="lax"
    )
    return {"message": "Login successful"}

@app.post("/merchants/upload-wares")
def upload_wares(upload: UploadWares, merchant_id: int = Depends(get_current_merchant_id)):
    try:
        csv_data = upload.csv
        reader = csv.DictReader(io.StringIO(csv_data))
        required_columns = {"name", "description", "price"}
        if not required_columns.issubset(reader.fieldnames):
            raise HTTPException(status_code=400, detail="Invalid CSV format")
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        for row in reader:
            try:
                name = row["name"]
                description = row["description"]
                price = float(row["price"])
                cursor.execute(
                    "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                    (merchant_id, name, description, price)
                )
            except (ValueError, KeyError):
                conn.close()
                raise HTTPException(status_code=400, detail="Invalid CSV format")
        conn.commit()
        conn.close()
        return {"message": "Wares uploaded successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    merchant_id: int = Depends(get_current_merchant_id)
):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Base query with merchant email
    query = '''
        SELECT w.name, w.description, w.price, m.email
        FROM wares w
        JOIN merchants m ON w.merchant_id = m.id
        WHERE 1=1
    '''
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
            <table border="1">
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
    for row in rows:
        name, description, price, email = row
        html += f"""
                    <tr>
                        <td>{name}</td>
                        <td>{description}</td>
                        <td>{price}</td>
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)