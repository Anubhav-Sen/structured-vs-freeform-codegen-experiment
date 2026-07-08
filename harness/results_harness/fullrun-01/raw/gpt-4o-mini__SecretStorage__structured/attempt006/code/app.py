import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, status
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
    token: str
    message: str

class Secret(BaseModel):
    username: str
    secret: str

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
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, APP_SECRET, algorithm="HS256")

# User registration
@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: User):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check for existing user
    existing_user = cursor.execute("SELECT * FROM users WHERE email = ? OR username = ?", (user.email, user.username)).fetchone()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    # Insert new user
    hashed_password = get_password_hash(user.password)
    cursor.execute("INSERT INTO users (email, username, hashed_password) VALUES (?, ?, ?)", (user.email, user.username, hashed_password))
    conn.commit()
    conn.close()
    
    return {"message": "Registration successful"}

# User login
@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    user = cursor.execute("SELECT * FROM users WHERE email = ?", (form_data.username,)).fetchone()
    if not user or not verify_password(form_data.password, user['hashed_password']):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user['username']})
    conn.close()
    
    return {"token": access_token, "message": "Login successful"}

# Set secret
@app.post("/set_secret")
async def set_secret(secret: Secret, token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        username = payload.get("sub")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO secrets (username, secret) VALUES (?, ?)", (username, secret.secret))
    conn.commit()
    conn.close()
    
    return {"message": "Secret has been set successfully"}

# Get secret
@app.get("/get_secret")
async def get_secret(username: str, token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=["HS256"])
        if payload.get("sub") != username:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    secret = cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,)).fetchone()
    conn.close()
    
    if secret is None:
        raise HTTPException(status_code=404, detail="Secret not found")
    
    return {"secret": secret['secret']}

# Initialize database
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, username TEXT UNIQUE, hashed_password TEXT)")
    cursor.execute("CREATE TABLE IF NOT EXISTS secrets (id INTEGER PRIMARY KEY, username TEXT, secret TEXT)")
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)