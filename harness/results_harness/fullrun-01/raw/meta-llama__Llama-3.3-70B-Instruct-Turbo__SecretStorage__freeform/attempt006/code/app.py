import os
import jwt
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from typing import Optional

# Initialize the FastAPI application
app = FastAPI()

# Initialize the SQLite database connection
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

# Define the token scheme
token_scheme = HTTPBearer()

# Define the application secret
app_secret = os.environ.get('APP_SECRET')

# Define the user model
class User(BaseModel):
    email: str
    username: str
    password: str

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the secret model
class Secret(BaseModel):
    username: str
    secret: str

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the authentication function
async def authenticate_user(email: str, password: str):
    cursor.execute('SELECT password FROM users WHERE email = ?', (email,))
    stored_password = cursor.fetchone()
    if stored_password and pwd_context.verify(password, stored_password[0]):
        return True
    return False

# Define the token verification function
async def verify_token(token: str):
    try:
        payload = jwt.decode(token, app_secret, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")

# Define the token dependency
async def token_dependency(token: HTTPAuthorizationCredentials = Depends(token_scheme)):
    return await verify_token(token.credentials)

# Define the register endpoint
@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: User):
    cursor.execute('SELECT * FROM users WHERE email = ? OR username = ?', (user.email, user.username))
    if cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use or invalid data")
    hashed_password = pwd_context.hash(user.password)
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()
    return {"message": "Registration successful"}

# Define the login endpoint
@app.post("/login", response_model=Token)
async def login(login: Login):
    if await authenticate_user(login.email, login.password):
        payload = {"email": login.email}
        token = jwt.encode(payload, app_secret, algorithm="HS256")
        return {"token": token, "message": "Login successful"}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

# Define the set secret endpoint
@app.post("/set_secret")
async def set_secret(secret: Secret, token: HTTPAuthorizationCredentials = Depends(token_scheme)):
    cursor.execute('SELECT * FROM users WHERE username = ?', (secret.username,))
    if not cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User not found")
    cursor.execute('INSERT OR REPLACE INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
    conn.commit()
    return {"message": "Secret has been set successfully"}

# Define the get secret endpoint
@app.get("/get_secret")
async def get_secret(username: str, token: HTTPAuthorizationCredentials = Depends(token_scheme)):
    cursor.execute('SELECT secret FROM secrets WHERE username = ?', (username,))
    secret = cursor.fetchone()
    if not secret:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Secret not found")
    return {"secret": secret[0]}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)