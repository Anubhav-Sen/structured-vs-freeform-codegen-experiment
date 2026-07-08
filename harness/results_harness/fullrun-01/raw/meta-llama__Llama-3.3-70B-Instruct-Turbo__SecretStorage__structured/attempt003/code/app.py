import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from datetime import datetime, timedelta

# Initialize the FastAPI app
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

# Define the token expiration time
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Define the token scheme
token_scheme = HTTPBearer()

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
    access_token: str
    token_type: str

# Define the token data model
class TokenData(BaseModel):
    username: str | None = None

# Function to verify password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Function to get password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Function to authenticate user
def authenticate_user(email: str, password: str):
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if not user:
        return False
    if not verify_password(password, user[2]):
        return False
    return True

# Function to get user
def get_user(email: str):
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if not user:
        return None
    return user

# Function to create access token
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = encode(to_encode, APP_SECRET, algorithm="HS256")
    return encoded_jwt

# Function to get current user
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(token_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode(token.credentials, APP_SECRET, algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = get_user(username)
    if user is None:
        raise credentials_exception
    return user

# Register endpoint
@app.post("/register", status_code=201)
async def register(user: User):
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Email already in use")
    hashed_password = get_password_hash(user.password)
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()
    return {"message": "Registration successful"}

# Login endpoint
@app.post("/login", response_model=Token)
async def login(email: str, password: str):
    if not authenticate_user(email, password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user = get_user(email)
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user[1]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# Set secret endpoint
@app.post("/set_secret")
async def set_secret(secret: Secret, current_user: str = Depends(get_current_user)):
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (secret.username,))
    if cursor.fetchone():
        cursor.execute('UPDATE secrets SET secret = ? WHERE username = ?', (secret.secret, secret.username))
    else:
        cursor.execute('INSERT INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
    conn.commit()
    return {"message": "Secret has been set successfully"}

# Get secret endpoint
@app.get("/get_secret")
async def get_secret(username: str, current_user: str = Depends(get_current_user)):
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (username,))
    secret = cursor.fetchone()
    if not secret:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return {"secret": secret[1]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)