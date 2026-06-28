import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "mysecret")

# Database setup
DATABASE = "db.sqlite3"

# FastAPI app initialization
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Models
class User(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserInDB(User):
    hashed_password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class Secret(BaseModel):
    username: str
    secret: str

# Create tables
def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                username TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS secrets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                secret TEXT NOT NULL
            )
        ''')
    conn.close()

init_db()

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, APP_SECRET, algorithm="HS256")

# Routes
@app.post("/register", status_code=201)
async def register(user: User):
    with get_db_connection() as conn:
        try:
            hashed_password = get_password_hash(user.password)
            conn.execute("INSERT INTO users (email, username, hashed_password) VALUES (?, ?, ?)",
                         (user.email, user.username, hashed_password))
            conn.commit()
            return {"message": "Registration successful"}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Email already in use or invalid data")

@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with get_db_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (form_data.username,)).fetchone()
        if not user or not verify_password(form_data.password, user["hashed_password"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        access_token = create_access_token(data={"sub": user["username"]})
        return {"access_token": access_token, "token_type": "bearer"}

@app.post("/set_secret")
async def set_secret(secret: Secret, token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        username = payload.get("sub")
        if username != secret.username:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        
        with get_db_connection() as conn:
            conn.execute("INSERT INTO secrets (username, secret) VALUES (?, ?)", (secret.username, secret.secret))
            conn.commit()
            return {"message": "Secret has been set successfully"}
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

@app.get("/get_secret")
async def get_secret(username: str, token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        if payload.get("sub") != username:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        
        with get_db_connection() as conn:
            secret = conn.execute("SELECT secret FROM secrets WHERE username = ?", (username,)).fetchone()
            if secret:
                return {"secret": secret["secret"]}
            else:
                raise HTTPException(status_code=404, detail="Secret not found")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)