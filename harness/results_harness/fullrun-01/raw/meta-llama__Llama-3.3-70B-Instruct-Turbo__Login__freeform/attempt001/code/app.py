import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from email_validator import validate_email, EmailNotValidError
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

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

# Define the application secret
APP_SECRET = os.getenv('APP_SECRET')

# Define the token model
class Token(BaseModel):
    token: str

# Define the login request model
class LoginRequest(BaseModel):
    email: str
    password: str

# Define the register request model
class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str

# Define the token bearer
token_bearer = HTTPBearer()

# Define the function to verify a password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Define the function to get a password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Define the function to create an access token
def create_access_token(data: dict):
    return encode(data, APP_SECRET, algorithm="HS256")

# Define the function to get the current user
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(token_bearer)):
    try:
        payload = decode(token.credentials, APP_SECRET, algorithms=["HS256"])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Define the login endpoint
@app.post("/login")
async def login(request: LoginRequest):
    # Validate the email
    try:
        validate_email(request.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Query the database for the user
    cursor.execute('SELECT * FROM users WHERE email = ?', (request.email,))
    user = cursor.fetchone()

    # Check if the user exists and the password is correct
    if user and verify_password(request.password, user[1]):
        # Create an access token
        access_token = create_access_token({"email": user[0]})

        # Return the access token
        return {"token": access_token, "message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid email or password")

# Define the register endpoint
@app.post("/register")
async def register(request: RegisterRequest):
    # Validate the email
    try:
        validate_email(request.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Query the database for the user
    cursor.execute('SELECT * FROM users WHERE email = ?', (request.email,))
    user = cursor.fetchone()

    # Check if the user already exists
    if user:
        raise HTTPException(status_code=400, detail="Email already in use or invalid data")

    # Hash the password
    hashed_password = get_password_hash(request.password)

    # Insert the user into the database
    cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (request.email, hashed_password, request.name))
    conn.commit()

    # Return a success message
    return {"message": "Registration successful"}, 201

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)