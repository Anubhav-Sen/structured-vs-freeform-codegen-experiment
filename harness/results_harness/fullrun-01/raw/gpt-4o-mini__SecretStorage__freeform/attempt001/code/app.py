import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta

# Load environment variables
APP_SECRET = os.getenv("APP_SECRET", "your_secret_key")
DATABASE = "db.sqlite3"

# Database setup
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            secret TEXT NOT NULL,
            FOREIGN KEY (username) REFERENCES users (username)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT token settings
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# FastAPI app
app = FastAPI()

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

class TokenData(BaseModel):
    username: str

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
    encoded_jwt = jwt.encode(to_encode, APP_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

def get_user(db, username: str):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    if user:
        return UserInDB(email=user[1], username=user[2], hashed_password=user[3])
    return None

def get_user_by_email(db, email: str):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    if user:
        return UserInDB(email=user[1], username=user[2], hashed_password=user[3])
    return None

# API Endpoints
@app.post("/register")
async def register(user: User):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (email, username, password) VALUES (?, ?, ?)",
                       (user.email, user.username, get_password_hash(user.password)))
        conn.commit()
        return {"message": "Registration successful"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    finally:
        conn.close()

@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = sqlite3.connect(DATABASE)
    user = get_user_by_email(conn, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/set_secret")
async def set_secret(secret: Secret, token: str = Depends(oauth2_scheme)):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username != secret.username:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        cursor.execute("INSERT INTO secrets (username, secret) VALUES (?, ?)", (secret.username, secret.secret))
        conn.commit()
        return {"message": "Secret has been set successfully"}
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    finally:
        conn.close()

@app.get("/get_secret")
async def get_secret(username: str, token: str = Depends(oauth2_scheme)):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=[ALGORITHM])
        token_username = payload.get("sub")
        if token_username != username:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
        secret = cursor.fetchone()
        if secret:
            return {"secret": secret[0]}
        raise HTTPException(status_code=404, detail="Secret not found")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)