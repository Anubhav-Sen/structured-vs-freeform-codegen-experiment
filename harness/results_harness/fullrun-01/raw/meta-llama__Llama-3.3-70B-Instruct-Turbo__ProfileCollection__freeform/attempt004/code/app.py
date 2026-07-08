import sqlite3
from fastapi import FastAPI, Form, File, UploadFile, Response, status
from fastapi.responses import JSONResponse
import os

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS profiles
             (username text PRIMARY KEY, profile_page text, profile_photo blob)''')

# Commit the changes and close the connection
conn.commit()
conn.close()

# Function to check if a profile exists
def profile_exists(username):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT * FROM profiles WHERE username=?", (username,))
    if c.fetchone():
        conn.close()
        return True
    conn.close()
    return False

# Function to add a new profile
@app.post("/add_profile", status_code=201)
async def add_profile(username: str = Form(...), profile_page: str = Form(...), profile_photo: UploadFile = File(...)):
    if profile_exists(username):
        return JSONResponse(status_code=403, content={"error": "Profile already exists, creation forbidden"})

    if not profile_photo.filename.endswith(".png"):
        return JSONResponse(status_code=400, content={"error": "Invalid profile photo format"})

    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    profile_photo_bytes = await profile_photo.read()
    c.execute("INSERT INTO profiles VALUES (?, ?, ?)", (username, profile_page, profile_photo_bytes))
    conn.commit()
    conn.close()

# Function to get a profile page
@app.get("/profile/{username}")
async def get_profile(username: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_page FROM profiles WHERE username=?", (username,))
    profile_page = c.fetchone()
    conn.close()
    if profile_page:
        return Response(content=profile_page[0], media_type="text/html")
    else:
        return JSONResponse(status_code=404, content={"error": "Profile not found"})

# Function to get a profile photo
@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_photo FROM profiles WHERE username=?", (username,))
    profile_photo = c.fetchone()
    conn.close()
    if profile_photo:
        return Response(content=profile_photo[0], media_type="image/png")
    else:
        return JSONResponse(status_code=404, content={"error": "Profile photo not found"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)