import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from email_validator import validate_email, EmailNotValidError
from typing import Optional

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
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

# Define the token scheme
security = HTTPBearer()

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the user model
class User(BaseModel):
    email: str
    password: str
    name: Optional[str] = None

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the login response model
class LoginResponse(BaseModel):
    token: str
    message: str

# Define the register response model
class RegisterResponse(BaseModel):
    message: str

# Define the login endpoint
@app.post("/login", response_model=LoginResponse)
async def login(user: User):
    # Validate the email
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=401, detail="Invalid email")

    # Query the database for the user
    cursor.execute('SELECT password FROM users WHERE email = ?', (user.email,))
    stored_password = cursor.fetchone()

    # Check if the user exists
    if not stored_password:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Verify the password
    if not pwd_context.verify(user.password, stored_password[0]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Generate a JWT token
    token = encode({"email": user.email}, APP_SECRET, algorithm="HS256")

    # Return the token and a success message
    return {"token": token, "message": "Login successful"}

# Define the register endpoint
@app.post("/register", response_model=RegisterResponse)
async def register(user: User):
    # Validate the email
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Query the database for the user
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    stored_user = cursor.fetchone()

    # Check if the user already exists
    if stored_user:
        raise HTTPException(status_code=400, detail="Email already in use")

    # Hash the password
    hashed_password = pwd_context.hash(user.password)

    # Insert the user into the database
    cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (user.email, hashed_password, user.name))
    conn.commit()

    # Return a success message
    return {"message": "Registration successful"}

# Define the token verification function
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(security)):
    # Verify the token
    try:
        payload = decode(token.credentials, APP_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Return the user's email
    return payload["email"]

# Start the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)