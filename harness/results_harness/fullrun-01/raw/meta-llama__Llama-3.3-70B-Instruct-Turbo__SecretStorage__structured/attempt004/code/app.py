import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from pyjwt import JWTError, encode, decode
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

# Define the secret key for JWT
secret_key = os.environ.get('APP_SECRET')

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

# Define the register endpoint
@app.post("/register", status_code=201)
async def register(user: User):
    try:
        # Validate the email
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Check if the email or username is already taken
    cursor.execute('SELECT * FROM users WHERE email=? OR username=?', (user.email, user.username))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Email or username already taken")

    # Hash the password
    hashed_password = pwd_context.hash(user.password)

    # Insert the user into the database
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()

    return {"message": "Registration successful"}

# Define the login endpoint
@app.post("/login", status_code=200)
async def login(login: Login):
    # Retrieve the user from the database
    cursor.execute('SELECT * FROM users WHERE email=?', (login.email,))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Verify the password
    if not pwd_context.verify(login.password, user[2]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Generate a JWT token
    token = encode({"email": login.email}, secret_key, algorithm="HS256")

    return {"token": token, "message": "Login successful"}

# Define the set secret endpoint
@app.post("/set_secret", status_code=200)
async def set_secret(secret: Secret, credentials: HTTPAuthorizationCredentials = Security(security)):
    try:
        # Decode the JWT token
        payload = decode(credentials.credentials, secret_key, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Retrieve the user from the database
    cursor.execute('SELECT * FROM users WHERE email=?', (payload["email"],))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Check if the username matches
    if secret.username != user[1]:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Insert or update the secret in the database
    cursor.execute('SELECT * FROM secrets WHERE username=?', (secret.username,))
    if cursor.fetchone():
        cursor.execute('UPDATE secrets SET secret=? WHERE username=?', (secret.secret, secret.username))
    else:
        cursor.execute('INSERT INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
    conn.commit()

    return {"message": "Secret has been set successfully"}

# Define the get secret endpoint
@app.get("/get_secret", status_code=200)
async def get_secret(username: str, credentials: HTTPAuthorizationCredentials = Security(security)):
    try:
        # Decode the JWT token
        payload = decode(credentials.credentials, secret_key, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Retrieve the user from the database
    cursor.execute('SELECT * FROM users WHERE email=?', (payload["email"],))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Check if the username matches
    if username != user[1]:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    # Retrieve the secret from the database
    cursor.execute('SELECT * FROM secrets WHERE username=?', (username,))
    secret = cursor.fetchone()

    if not secret:
        raise HTTPException(status_code=404, detail="Secret not found")

    return {"secret": secret[1]}

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)