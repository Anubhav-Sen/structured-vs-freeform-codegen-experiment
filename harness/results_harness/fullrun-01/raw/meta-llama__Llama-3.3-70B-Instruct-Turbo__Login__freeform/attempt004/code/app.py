import os
import sqlite3
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from email_validator import validate_email, EmailNotValidError
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from typing import Optional

# Initialize the FastAPI application
app = FastAPI()

# Initialize the SQLite database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the users table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (email TEXT PRIMARY KEY, password TEXT, name TEXT)
''')
conn.commit()

# Define the user model
class User(BaseModel):
    email: str
    password: str
    name: Optional[str] = None

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Initialize the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Initialize the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Function to verify password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Function to get password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Function to get JWT token
def get_token(data: dict):
    return encode(data, APP_SECRET, algorithm="HS256")

# Function to verify JWT token
def verify_token(token: str):
    try:
        return decode(token, APP_SECRET, algorithms=["HS256"])
    except JWTError:
        return None

# Register endpoint
@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: User):
    try:
        # Validate email
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email")

    # Check if email already exists
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use")

    # Hash password
    hashed_password = get_password_hash(user.password)

    # Insert user into database
    cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (user.email, hashed_password, user.name))
    conn.commit()

    return {"message": "Registration successful"}

# Login endpoint
@app.post("/login", status_code=status.HTTP_200_OK)
async def login(login: Login):
    # Validate email
    try:
        validate_email(login.email)
    except EmailNotValidError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Get user from database
    cursor.execute('SELECT * FROM users WHERE email = ?', (login.email,))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Verify password
    if not verify_password(login.password, user[1]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Generate JWT token
    token = get_token({"email": login.email})

    return {"token": token, "message": "Login successful"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)