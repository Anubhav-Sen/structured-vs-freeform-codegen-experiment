import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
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

# Database initialization
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                name TEXT NOT NULL
            )
        ''')
        conn.commit()

# User models
class User(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserInDB(User):
    hashed_password: str

# Utility functions
def get_user(db, email: str):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    row = cursor.fetchone()
    if row:
        return UserInDB(email=row[1], hashed_password=row[2], name=row[3])
    return None

def create_user(db, user: User):
    hashed_password = pwd_context.hash(user.password)
    cursor = db.cursor()
    try:
        cursor.execute("INSERT INTO users (email, hashed_password, name) VALUES (?, ?, ?)",
                       (user.email, hashed_password, user.name))
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already in use")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, APP_SECRET, algorithm="HS256")

# Initialize database
init_db()

# Routes
@app.post("/register", status_code=201)
async def register(user: User):
    with sqlite3.connect(DATABASE) as db:
        create_user(db, user)
    return {"message": "Registration successful"}

@app.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with sqlite3.connect(DATABASE) as db:
        user = get_user(db, form_data.username)
        if not user or not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        access_token = create_access_token(data={"sub": user.email})
        return {"token": access_token, "message": "Login successful"}

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)