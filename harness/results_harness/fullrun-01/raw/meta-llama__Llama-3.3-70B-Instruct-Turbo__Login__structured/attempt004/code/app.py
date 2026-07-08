import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from email_validator import validate_email, EmailNotValidError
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

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the token secret
token_secret = os.environ.get('APP_SECRET')

# Define the token expiration time (in seconds)
token_expiration = 3600

# Define the HTTP Bearer authentication scheme
security = HTTPBearer()

# Define the user model
class User(BaseModel):
    email: str
    password: str
    name: Optional[str]

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the registration response model
class RegistrationResponse(BaseModel):
    message: str

# Define the login response model
class LoginResponse(BaseModel):
    token: str
    message: str

# Define the function to verify a password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Define the function to get a password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Define the function to create an access token
def create_access_token(data: dict, expires_delta: Optional[int] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = int(os.time()) + expires_delta
    else:
        expire = int(os.time()) + token_expiration
    to_encode.update({"exp": expire})
    encoded_jwt = encode(to_encode, token_secret, algorithm="HS256")
    return encoded_jwt

# Define the function to get the current user
async def get_current_user(token: str = Depends(security)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode(token.credentials, token_secret, algorithms=["HS256"])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if user is None:
        raise credentials_exception
    return user

# Define the registration endpoint
@app.post("/register", response_model=RegistrationResponse, status_code=201)
async def register(user: User):
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    if cursor.fetchone() is not None:
        raise HTTPException(status_code=400, detail="Email already in use")
    hashed_password = get_password_hash(user.password)
    cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (user.email, hashed_password, user.name))
    conn.commit()
    return {"message": "Registration successful"}

# Define the login endpoint
@app.post("/login", response_model=LoginResponse)
async def login(user: User):
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    stored_user = cursor.fetchone()
    if stored_user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not verify_password(user.password, stored_user[1]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token_expires = int(os.time()) + token_expiration
    access_token = create_access_token(data={"sub": user.email})
    return {"token": access_token, "message": "Login successful"}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)