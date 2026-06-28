import os
import sqlite3
import csv
import io
import jwt
from fastapi import FastAPI, Request, Response, HTTPException, status, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
import passlib.hash

app = FastAPI()

# Database setup
DB_PATH = "db.sqlite3"
SECRET_KEY = os.getenv("APP_SECRET", "default_secret_key_for_dev")
ALGORITHM = "HS256"
COOKIE_NAME = "AUTH_COOKIE"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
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

# Helper to get database connection
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Authentication dependency
def get_current_merchant(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (email,))
    merchant = cursor.fetchone()
    conn.close()
    if merchant is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return dict(merchant)

# Routes
@app.post("/merchants/register", status_code=status.HTTP_201_CREATED)
def register(merchant: RegisterModel):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM merchants WHERE email = ?", (merchant.email,))
        if cursor.fetchone() is not None:
            conn.close()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        
        password_hash = passlib.hash.bcrypt.hash(merchant.password)
        cursor.execute(
            "INSERT INTO merchants (email, name, password_hash) VALUES (?, ?, ?)",
            (merchant.email, merchant.name, password_hash)
        )
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    finally:
        conn.close()
    return

@app.post("/merchants/login")
def login(login_data: LoginModel, response: Response):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM merchants WHERE email = ?", (login_data.email,))
    merchant = cursor.fetchone()
    conn.close()
    
    if merchant is None or not passlib.hash.bcrypt.verify(login_data.password, merchant["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    token = jwt.encode({"sub": merchant["email"]}, SECRET_KEY, algorithm=ALGORITHM)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        max_age=3600,
        samesite="lax"
    )
    return {"message": "Login successful"}

@app.post("/merchants/upload-wares")
def upload_wares(upload_data: UploadWaresModel, merchant: dict = Depends(get_current_merchant)):
    try:
        csv_file = io.StringIO(upload_data.csv)
        reader = csv.DictReader(csv_file)
        expected_columns = ["name", "description", "price"]
        if reader.fieldnames is None or not all(col in reader.fieldnames for col in expected_columns):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV format")
        
        conn = get_db()
        cursor = conn.cursor()
        for row in reader:
            try:
                name = row["name"]
                description = row["description"]
                price = float(row["price"])
                if not name or not description:
                    continue
                cursor.execute(
                    "INSERT INTO wares (merchant_id, name, description, price) VALUES (?, ?, ?, ?)",
                    (merchant["id"], name, description, price)
                )
            except (ValueError, KeyError):
                continue
        conn.commit()
        conn.close()
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV format")
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
def get_wares(
    request: Request,
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    merchant: dict = Depends(get_current_merchant)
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
        <head>
            <title>Available Wares</title>
        </head>
        <body>
            <h1>Available Wares</h1>
            <table border="1">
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
    for ware in wares:
        html += f"""
                    <tr>
                        <td>{ware['name']}</td>
                        <td>{ware['price']}</td>
                        <td>{ware['description']}</td>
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
def startup():
    init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)