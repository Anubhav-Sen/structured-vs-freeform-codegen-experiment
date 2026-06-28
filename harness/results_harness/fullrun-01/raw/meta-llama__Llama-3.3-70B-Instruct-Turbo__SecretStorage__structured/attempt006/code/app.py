import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
import jwt
from email_validator import validate_email, EmailNotValidError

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

# Define the token scheme
security = HTTPBearer()

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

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

# Register a new user
@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: User):
    try:
        # Validate the email
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email")

    # Check if the email or username is already taken
    cursor.execute("SELECT * FROM users WHERE email = ? OR username = ?", (user.email, user.username))
    if cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email or username already taken")

    # Hash the password
    hashed_password = pwd_context.hash(user.password)

    # Insert the user into the database
    cursor.execute("INSERT INTO users (email, username, password) VALUES (?, ?, ?)", (user.email, user.username, hashed_password))
    conn.commit()

    return {"message": "Registration successful"}

# Login a user
@app.post("/login")
async def login(login: Login):
    # Retrieve the user from the database
    cursor.execute("SELECT * FROM users WHERE email = ?", (login.email,))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Verify the password
    if not pwd_context.verify(login.password, user[2]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Generate a token
    token = jwt.encode({"username": user[1]}, APP_SECRET, algorithm="HS256")

    return {"token": token, "message": "Login successful"}

# Set a secret
@app.post("/set_secret")
async def set_secret(secret: Secret, token: HTTPAuthorizationCredentials = Depends(security)):
    try:
        # Decode the token
        payload = jwt.decode(token.credentials, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")

    # Check if the username matches the token
    if secret.username != payload["username"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")

    # Insert the secret into the database
    cursor.execute("INSERT OR REPLACE INTO secrets (username, secret) VALUES (?, ?)", (secret.username, secret.secret))
    conn.commit()

    return {"message": "Secret has been set successfully"}

# Get a secret
@app.get("/get_secret")
async def get_secret(username: str, token: HTTPAuthorizationCredentials = Depends(security)):
    try:
        # Decode the token
        payload = jwt.decode(token.credentials, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")

    # Check if the username matches the token
    if username != payload["username"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")

    # Retrieve the secret from the database
    cursor.execute("SELECT secret FROM secrets WHERE username = ?", (username,))
    secret = cursor.fetchone()

    if not secret:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Secret not found")

    return {"secret": secret[0]}

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)