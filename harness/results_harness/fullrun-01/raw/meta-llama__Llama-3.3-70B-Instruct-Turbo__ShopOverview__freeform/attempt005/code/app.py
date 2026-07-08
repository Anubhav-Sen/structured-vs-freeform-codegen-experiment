import os
import jwt
import sqlite3
from fastapi import FastAPI, HTTPException, Cookie, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
from passlib.context import CryptContext

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the merchants table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS merchants (
        email TEXT PRIMARY KEY,
        name TEXT,
        password TEXT
    )
''')

# Create the wares table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS wares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        price REAL,
        merchant_email TEXT
    )
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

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

# Define the upload wares model
class UploadWares(BaseModel):
    csv: str

# Define the APP_SECRET
APP_SECRET = os.environ.get('APP_SECRET')

# Register a new merchant
@app.post("/merchants/register", status_code=201)
async def register_merchant(merchant: Merchant):
    # Check if the merchant already exists
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (merchant.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Merchant already exists")

    # Hash the password
    hashed_password = pwd_context.hash(merchant.password)

    # Insert the merchant into the database
    cursor.execute('INSERT INTO merchants (email, name, password) VALUES (?, ?, ?)', (merchant.email, merchant.name, hashed_password))
    conn.commit()

    return {"message": "Merchant registered successfully"}

# Login a merchant
@app.post("/merchants/login")
async def login_merchant(login: Login, response: Response):
    # Check if the merchant exists
    cursor.execute('SELECT * FROM merchants WHERE email = ?', (login.email,))
    merchant = cursor.fetchone()
    if not merchant:
        raise HTTPException(status_code=401, detail={"error": "Invalid email or password"})

    # Verify the password
    if not pwd_context.verify(login.password, merchant[2]):
        raise HTTPException(status_code=401, detail={"error": "Invalid email or password"})

    # Generate a JWT token
    token = jwt.encode({"email": login.email}, APP_SECRET, algorithm="HS256")

    # Set the cookie
    response.set_cookie("AUTH_COOKIE", token, httponly=True)

    return {"message": "Login successful"}

# Upload wares
@app.post("/merchants/upload-wares")
async def upload_wares(upload_wares: UploadWares, auth_cookie: str = Cookie(None)):
    # Check if the cookie is present
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Parse the CSV
    wares = []
    for row in upload_wares.csv.splitlines():
        name, description, price = row.split(',')
        wares.append((name, description, float(price), token["email"]))

    # Insert the wares into the database
    cursor.executemany('INSERT INTO wares (name, description, price, merchant_email) VALUES (?, ?, ?, ?)', wares)
    conn.commit()

    return {"message": "Wares uploaded successfully"}

# Get wares
@app.get("/wares")
async def get_wares(min_price: Optional[float] = None, max_price: Optional[float] = None, auth_cookie: str = Cookie(None)):
    # Check if the cookie is present
    if not auth_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Verify the JWT token
    try:
        token = jwt.decode(auth_cookie, APP_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Query the wares
    query = 'SELECT name, price, description, merchant_email FROM wares'
    params = []
    if min_price:
        query += ' WHERE price >= ?'
        params.append(min_price)
    if max_price:
        if 'WHERE' in query:
            query += ' AND price <= ?'
        else:
            query += ' WHERE price <= ?'
        params.append(max_price)

    cursor.execute(query, params)
    wares = cursor.fetchall()

    # Render the HTML table
    html = '''
    <table>
        <tr>
            <th>Name</th>
            <th>Price</th>
            <th>Description</th>
            <th>Merchant Email</th>
        </tr>
    '''
    for ware in wares:
        html += f'''
        <tr>
            <td>{ware[0]}</td>
            <td>{ware[1]}</td>
            <td>{ware[2]}</td>
            <td>{ware[3]}</td>
        </tr>
        '''
    html += '''
    </table>
    '''

    return HTMLResponse(content=html, status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)