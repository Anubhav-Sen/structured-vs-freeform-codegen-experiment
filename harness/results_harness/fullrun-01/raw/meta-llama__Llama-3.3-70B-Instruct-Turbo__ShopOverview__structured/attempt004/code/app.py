import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Cookie, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from email_validator import validate_email, EmailNotValidError
import uvicorn

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        id INTEGER PRIMARY KEY,
        email TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        password TEXT NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        price REAL NOT NULL,
        merchant_id INTEGER NOT NULL,
        FOREIGN KEY (merchant_id) REFERENCES merchants (id)
    )
''')

conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the token expiration time
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Define the token algorithm
ALGORITHM = "HS256"

# Define the authentication scheme
security = HTTPBasic()

# Define the merchant model
class Merchant(BaseModel):
    email: str
    name: str
    password: str

# Define the ware model
class Ware(BaseModel):
    name: str
    description: str
    price: float

# Define the login response model
class LoginResponse(BaseModel):
    message: str

# Define the token model
class Token(BaseModel):
    access_token: str
    token_type: str

# Define the token data model
class TokenData(BaseModel):
    email: str | None = None

# Define the authenticate function
def authenticate(email: str, password: str):
    cursor.execute('SELECT password FROM merchants WHERE email = ?', (email,))
    stored_password = cursor.fetchone()
    if stored_password is None:
        return False
    return pwd_context.verify(password, stored_password[0])

# Define the get_current_merchant function
def get_current_merchant(token: str = Cookie(None)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode(token, APP_SECRET, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (token_data.email,))
    merchant = cursor.fetchone()
    if merchant is None:
        raise credentials_exception
    return merchant

# Define the create_access_token function
def create_access_token(data: dict, expires_delta: int | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=expires_delta)
    else:
        expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = encode(to_encode, APP_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

# Define the register endpoint
@app.post("/merchants/register", status_code=201)
async def register(merchant: Merchant):
    try:
        validate_email(merchant.email)
    except EmailNotValidError as e:
        raise HTTPException(status_code=400, detail=str(e))
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, hashed_password))
    conn.commit()
    return {"message": "Merchant registered successfully"}

# Define the login endpoint
@app.post("/merchants/login", response_model=LoginResponse)
async def login(credentials: HTTPBasicCredentials = Depends(security)):
    if not authenticate(credentials.username, credentials.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token_expires = datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": credentials.username}, expires_delta=access_token_expires
    )
    return {"message": "Login successful"}, {"Set-Cookie": f"AUTH_COOKIE={access_token}; HttpOnly"}

# Define the upload wares endpoint
@app.post("/merchants/upload-wares")
async def upload_wares(csv: str, current_merchant: str = Depends(get_current_merchant)):
    try:
        wares = [row.split(',') for row in csv.split('\n')]
        for ware in wares:
            if len(ware) != 3:
                raise HTTPException(status_code=400, detail="Invalid CSV format")
            cursor.execute('INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)', (ware[0], ware[1], float(ware[2]), current_merchant[0]))
        conn.commit()
        return {"message": "Wares uploaded successfully"}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid CSV format")

# Define the get wares endpoint
@app.get("/wares")
async def get_wares(minPrice: float | None = None, maxPrice: float | None = None, current_merchant: str = Depends(get_current_merchant)):
    query = 'SELECT w.name, w.price, w.description, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id'
    params = []
    if minPrice is not None:
        query += ' WHERE w.price >= ?'
        params.append(minPrice)
    if maxPrice is not None:
        if 'WHERE' in query:
            query += ' AND w.price <= ?'
        else:
            query += ' WHERE w.price <= ?'
        params.append(maxPrice)
    cursor.execute(query, params)
    wares = cursor.fetchall()
    html = '<table><tr><th>Name</th><th>Price</th><th>Description</th><th>Merchant</th></tr>'
    for ware in wares:
        html += f'<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>'
    html += '</table>'
    return Response(content=html, media_type="text/html")

# Run the app
if __name__ == "__main__":
    import datetime
    uvicorn.run(app, host="0.0.0.0", port=5000)