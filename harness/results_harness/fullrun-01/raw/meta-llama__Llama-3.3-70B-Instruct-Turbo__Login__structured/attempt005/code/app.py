import os
import jwt
import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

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

# Initialize the password context
pwd_context = CryptContext(schemes=['bcrypt'], default='bcrypt')

# Initialize the application secret
app_secret = os.environ.get('APP_SECRET')

# Define the security scheme
security = HTTPBearer()

# Define the user model
class User(BaseModel):
    email: str
    password: str
    name: str

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the token model
class Token(BaseModel):
    token: str
    message: str

# Define the registration endpoint
@app.post('/register', status_code=201)
async def register(user: User):
    try:
        # Validate the email
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail='Invalid email')

    # Check if the user already exists
    cursor.execute('SELECT * FROM users WHERE email = ?', (user.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail='Email already in use')

    # Hash the password
    hashed_password = pwd_context.hash(user.password)

    # Insert the user into the database
    cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (user.email, hashed_password, user.name))
    conn.commit()

    return {'message': 'Registration successful'}

# Define the login endpoint
@app.post('/login', status_code=200)
async def login(login: Login):
    # Retrieve the user from the database
    cursor.execute('SELECT * FROM users WHERE email = ?', (login.email,))
    user = cursor.fetchone()

    if not user:
        raise HTTPException(status_code=401, detail='Invalid email or password')

    # Verify the password
    if not pwd_context.verify(login.password, user[1]):
        raise HTTPException(status_code=401, detail='Invalid email or password')

    # Generate a JWT token
    token = jwt.encode({'email': login.email}, app_secret, algorithm='HS256')

    return {'token': token, 'message': 'Login successful'}

# Start the web server
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)