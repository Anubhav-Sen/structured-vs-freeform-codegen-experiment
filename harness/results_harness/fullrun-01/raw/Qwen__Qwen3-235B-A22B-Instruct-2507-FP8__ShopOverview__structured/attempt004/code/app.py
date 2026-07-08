import os
import sqlite3
import csv
import io
import jwt
from fastapi import FastAPI, Request, Response, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
import datetime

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
            merchant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (merchant_id) REFERENCES merchants (id)
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Models
class RegisterRequest(BaseModel):
    email: str
    name: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class UploadWaresRequest(BaseModel):
    csv: str

# Security
SECRET_KEY = os.getenv("APP_SECRET", "default_secret")
ALGORITHM = "HS256"
COOKIE_NAME = "AUTH_COOKIE"

def hash_password(password: str) -> str:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    return pwd_context.verify(plain_password, hashed_password)

def create_jwt_token(merchant_id: int) -> str:
    expire = datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    to_encode = {"sub": str(merchant_id), "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_jwt_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except jwt.PyJWTError:
        return None

def get_current_merchant_id(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    merchant_id = decode_jwt_token(token)
    if not merchant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return merchant_id

# Routes
@app.post("/merchants/register", status_code=status.HTTP_201_CREATED)
def register_merchant(request: RegisterRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Check if merchant with email already exists
        cursor.execute("SELECT id FROM merchants WHERE email = ?", (request.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        
        password_hash = hash_password(request.password)
        cursor.execute(
            "INSERT INTO merchants (email, name, password_hash) VALUES (?, ?, ?)",
            (request.email, request.name, password_hash)
        )
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    finally:
        conn.close()
    return

@app.post("/merchants/login")
def login_merchant(request: LoginRequest, response: Response):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, password_hash FROM merchants WHERE email = ?", (request.email,))
        row = cursor.fetchone()
        if not row or not verify_password(request.password, row[1]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        
        merchant_id = row[0]
        token = create_jwt_token(merchant_id)
        
        # Set cookie
        response.set_cookie(
            key=COOKIE_NAME,
            value=token,
            httponly=True,
            max_age=3600*24,  # 24 hours
            path="/",
            secure=False,  # Set to True in production with HTTPS
            samesite="lax"
        )
        return {"message": "Login successful"}
    finally:
        conn.close()

@app.post("/merchants/upload-wares")
def upload_wares(request: UploadWaresRequest, req: Request):
    merchant_id = get_current_merchant_id(req)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Parse CSV
        csv_data = request.csv.strip()
        if not csv_data:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty CSV")
        
        csv_file = io.StringIO(csv_data)
        reader = csv.reader(csv_file)
        
        for row in reader:
            if len(row) != 3:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV format")
            name, description, price_str = row
            try:
                price = float(price_str)
            except ValueError:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid price in CSV")
            
            cursor.execute(
                "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                (merchant_id, name, description, price)
            )
        
        conn.commit()
        return {"message": "Wares uploaded successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    finally:
        conn.close()

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None
):
    get_current_merchant_id(request)  # Authenticate
    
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
    <table border="1" cellpadding="5" cellspacing="0">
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
        html += f"""
            <tr>
                <td>{row[0]}</td>
                <td>{row[1]}</td>
                <td>{row[2]:.2f}</td>
                <td>{row[3]}</td>
            </tr>
        """
    html += """
        </tbody>
    </table>
    """
    
    return HTMLResponse(content=html)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)