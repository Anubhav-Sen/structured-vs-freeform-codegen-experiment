import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Cookie
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
import jwt
from datetime import datetime, timedelta

app = FastAPI()
DATABASE = 'db.sqlite3'
SECRET_KEY = os.getenv("APP_SECRET", "mysecret")  # Default secret for testing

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
                merchant_email TEXT NOT NULL,
                FOREIGN KEY (merchant_email) REFERENCES merchants (email)
            )
        ''')
        conn.commit()

init_db()

class MerchantRegister(BaseModel):
    email: EmailStr
    name: str
    password: str

class MerchantLogin(BaseModel):
    email: EmailStr
    password: str

class WaresUpload(BaseModel):
    csv: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_jwt_token(email: str):
    expiration = datetime.utcnow() + timedelta(days=1)
    token = jwt.encode({"sub": email, "exp": expiration}, SECRET_KEY, algorithm="HS256")
    return token

def verify_jwt_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

@app.post("/merchants/register", status_code=201)
async def register(merchant: MerchantRegister):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)",
                           (merchant.email, merchant.name, merchant.password))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already registered")

@app.post("/merchants/login")
async def login(merchant: MerchantLogin):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM merchants WHERE email = ? AND password = ?",
                       (merchant.email, merchant.password))
        user = cursor.fetchone()
        if user:
            token = create_jwt_token(user[1])  # user[1] is the email
            response = {"message": "Login successful"}
            return response, {"Set-Cookie": f"AUTH_COOKIE={token}; HttpOnly"}
        else:
            raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/merchants/upload-wares")
async def upload_wares(wares: WaresUpload, auth: str = Cookie(None)):
    email = verify_jwt_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    rows = wares.csv.strip().split("\n")
    for row in rows[1:]:  # Skip header
        name, description, price = row.split(",")
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)",
                           (name.strip(), description.strip(), float(price.strip()), email))
            conn.commit()
    return {"message": "Wares uploaded successfully"}

@app.get("/wares", response_class=HTMLResponse)
async def get_wares(minPrice: float = None, maxPrice: float = None, auth: str = Cookie(None)):
    email = verify_jwt_token(auth)
    if not email:
        raise HTTPException(status_code=401, detail="Unauthorized")

    query = "SELECT name, description, price, merchant_email FROM wares WHERE 1=1"
    params = []
    if minPrice is not None:
        query += " AND price >= ?"
        params.append(minPrice)
    if maxPrice is not None:
        query += " AND price <= ?"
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)