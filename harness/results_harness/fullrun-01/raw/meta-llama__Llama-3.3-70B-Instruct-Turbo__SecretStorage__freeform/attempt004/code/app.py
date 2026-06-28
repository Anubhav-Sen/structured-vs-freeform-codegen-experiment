import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from email_validator import validate_email, EmailNotValidError
from typing import Optional

# Initialize the FastAPI application
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the users table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (email TEXT PRIMARY KEY, username TEXT, password TEXT)
''')

# Create the secrets table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS secrets
    (username TEXT PRIMARY KEY, secret TEXT)
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the security scheme
security = HTTPBearer()

# Define the user model
class User(BaseModel):
    email: str
    username: str
    password: str

# Define the secret model
class Secret(BaseModel):
    username: str
    secret: str

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the get secret model
class GetSecret(BaseModel):
    username: str

# Define the verify password function
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Define the get password hash function
def get_password_hash(password):
    return pwd_context.hash(password)

# Define the authenticate user function
def authenticate_user(email: str, password: str):
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if not user:
        return False
    if not verify_password(password, user[2]):
        return False
    return True

# Define the get token function
def get_token(email: str, password: str):
    if not authenticate_user(email, password):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    payload = {"email": email}
    token = encode(payload, APP_SECRET, algorithm="HS256")
    return token

# Define the get current user function
async def get_current_user(token: str = Depends(security)):
    try:
        payload = decode(token.credentials, APP_SECRET, algorithms=["HS256"])
        email = payload.get("email")
        if email is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )
        return user
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

# Define the register endpoint
@app.post("/register", status_code=201)
async def register(user: User):
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    if cursor.fetchone():
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    cursor.execute('SELECT * FROM users WHERE username = ?', (user.username,))
    if cursor.fetchone():
        raise HTTPException(
            status_code=400,
            detail="Email already in use or invalid data"
        )
    hashed_password = get_password_hash(user.password)
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()
    return {"message": "Registration successful"}

# Define the login endpoint
@app.post("/login", response_model=Token)
async def login(login: Login):
    token = get_token(login.email, login.password)
    return {"token": token, "message": "Login successful"}

# Define the set secret endpoint
@app.post("/set_secret", response_model=Token)
async def set_secret(secret: Secret, current_user: str = Depends(get_current_user)):
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (secret.username,))
    if cursor.fetchone():
        cursor.execute('UPDATE secrets SET secret = ? WHERE username = ?', (secret.secret, secret.username))
    else:
        cursor.execute('INSERT INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
    conn.commit()
    return {"message": "Secret has been set successfully"}

# Define the get secret endpoint
@app.get("/get_secret", response_model=GetSecret)
async def get_secret(username: str, current_user: str = Depends(get_current_user)):
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (username,))
    secret = cursor.fetchone()
    if not secret:
        raise HTTPException(
            status_code=404,
            detail="Secret not found"
        )
    return {"secret": secret[1]}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)