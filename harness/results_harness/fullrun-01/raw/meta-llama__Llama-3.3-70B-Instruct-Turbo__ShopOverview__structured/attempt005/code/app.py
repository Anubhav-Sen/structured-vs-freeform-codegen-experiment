import os
import sqlite3
import jwt
from fastapi import FastAPI, HTTPException, Response, Cookie, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from typing import Optional
from email_validator import validate_email, EmailNotValidError
from passlib.context import CryptContext
from starlette.responses import HTMLResponse

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        id INTEGER PRIMARY KEY,
        email TEXT UNIQUE,
        name TEXT,
        password TEXT
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY,
        name TEXT,
        description TEXT,
        price REAL,
        merchant_id INTEGER,
        FOREIGN KEY (merchant_id) REFERENCES merchants (id)
    )
''')

conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the secret key
secret_key = os.environ.get('APP_SECRET')

# Define the token expiration time
token_expiration = 3600  # 1 hour

# Define the merchant model
class Merchant(BaseModel):
    email: str
    name: str
    password: str

# Define the ware model
class Ware(BaseModel):
    name: str
    description: str
    price: float

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the authentication scheme
security = HTTPBearer()

# Define the authentication function
def authenticate(email: str, password: str):
    cursor.execute('SELECT password FROM merchants WHERE email = ?', (email,))
    stored_password = cursor.fetchone()
    if stored_password and pwd_context.verify(password, stored_password[0]):
        return True
    return False

# Define the token generation function
def generate_token(email: str):
    payload = {'email': email, 'exp': token_expiration}
    token = jwt.encode(payload, secret_key, algorithm='HS256')
    return token

# Define the token verification function
def verify_token(token: str):
    try:
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload['email']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# Define the register endpoint
@app.post('/merchants/register', status_code=201)
def register(merchant: Merchant):
    try:
        validate_email(merchant.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail='Invalid email')
    hashed_password = pwd_context.hash(merchant.password)
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, hashed_password))
    conn.commit()
    return {'message': 'Merchant registered successfully'}

# Define the login endpoint
@app.post('/merchants/login')
def login(login: Login):
    if authenticate(login.email, login.password):
        token = generate_token(login.email)
        return Response(content={'message': 'Login successful'}, media_type='application/json', headers={'Set-Cookie': f'AUTH_COOKIE={token}; HttpOnly; Secure'})
    raise HTTPException(status_code=401, detail='Invalid email or password')

# Define the upload wares endpoint
@app.post('/merchants/upload-wares')
def upload_wares(csv: str, auth_cookie: str = Cookie(None)):
    email = verify_token(auth_cookie)
    if email is None:
        raise HTTPException(status_code=401, detail='Unauthorized')
    cursor.execute('SELECT id FROM merchants WHERE email = ?', (email,))
    merchant_id = cursor.fetchone()[0]
    wares = [row.split(',') for row in csv.split('\n')]
    for ware in wares:
        if len(ware) != 3:
            raise HTTPException(status_code=400, detail='Invalid CSV format')
        cursor.execute('INSERT INTO wares (name, description, price, merchant_id) VALUES (?, ?, ?, ?)', (ware[0], ware[1], float(ware[2]), merchant_id))
    conn.commit()
    return {'message': 'Wares uploaded successfully'}

# Define the get wares endpoint
@app.get('/wares')
def get_wares(min_price: Optional[float] = None, max_price: Optional[float] = None, auth_cookie: str = Cookie(None)):
    email = verify_token(auth_cookie)
    if email is None:
        raise HTTPException(status_code=401, detail='Unauthorized')
    query = 'SELECT w.name, w.price, w.description, m.email FROM wares w JOIN merchants m ON w.merchant_id = m.id'
    params = []
    conditions = []
    if min_price is not None:
        conditions.append('w.price >= ?')
        params.append(min_price)
    if max_price is not None:
        conditions.append('w.price <= ?')
        params.append(max_price)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    cursor.execute(query, params)
    wares = cursor.fetchall()
    html = '<table><tr><th>Name</th><th>Price</th><th>Description</th><th>Merchant</th></tr>'
    for ware in wares:
        html += f'<tr><td>{ware[0]}</td><td>{ware[1]}</td><td>{ware[2]}</td><td>{ware[3]}</td></tr>'
    html += '</table>'
    return HTMLResponse(content=html, media_type='text/html')

# Run the app
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)