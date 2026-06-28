import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
from dotenv import load_dotenv

load_dotenv()

# Load APP_SECRET from environment variables
APP_SECRET = os.getenv("APP_SECRET")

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
    password: str
    name: str

class UserInDB(User):
    hashed_password: str

class LoginResponse(BaseModel):
    token: str
    message: str

class ErrorResponse(BaseModel):
    message: str

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_jwt_token(email: str):
    return jwt.encode({"sub": email}, APP_SECRET, algorithm="HS256")

# API Endpoints
@app.post("/register", response_model=ErrorResponse, status_code=201)
def register(user: User):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user already exists
    cursor.execute("SELECT * FROM users WHERE email = ?", (user.email,))
    if cursor.fetchone() is not None:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")
    
    # Insert new user
    hashed_password = get_password_hash(user.password)
    cursor.execute("INSERT INTO users (email, hashed_password, name) VALUES (?, ?, ?)",
                   (user.email, hashed_password, user.name))
    conn.commit()
    conn.close()
    
    return {"message": "Registration successful"}

@app.post("/login", response_model=LoginResponse, responses={401: {"model": ErrorResponse}})
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch user
    cursor.execute("SELECT * FROM users WHERE email = ?", (form_data.username,))
    user = cursor.fetchone()
    
    if user is None or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_jwt_token(user["email"])
    conn.close()
    
    return {"token": token, "message": "Login successful"}

# Create users table if it doesn't exist
def init_db():
    conn = get_db_connection()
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
    conn.close()

# Initialize the database
init_db()

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)