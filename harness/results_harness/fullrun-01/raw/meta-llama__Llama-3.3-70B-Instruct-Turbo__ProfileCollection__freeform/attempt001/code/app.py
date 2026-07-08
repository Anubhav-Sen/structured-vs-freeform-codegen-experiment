import sqlite3
from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os
from typing import Optional

# Create a new FastAPI application
app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the profiles table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS profiles
    (username TEXT PRIMARY KEY, profile_page BLOB, profile_photo BLOB)
''')
conn.commit()

class Profile(BaseModel):
    username: str
    profile_page: str
    profile_photo: str

# Endpoint to add a new profile
@app.post("/add_profile")
async def add_profile(username: str, profile_page: bytes = File(...), profile_photo: bytes = File(...)):
    # Check if the profile already exists
    cursor.execute('SELECT * FROM profiles WHERE username = ?', (username,))
    if cursor.fetchone():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Profile already exists, creation forbidden")
    
    # Insert the new profile into the database
    cursor.execute('INSERT INTO profiles VALUES (?, ?, ?)', (username, profile_page, profile_photo))
    conn.commit()
    
    return {"message": "Profile created successfully"}, status.HTTP_201_CREATED

# Endpoint to retrieve a profile page
@app.get("/profile/{username}")
async def get_profile(username: str):
    # Retrieve the profile page from the database
    cursor.execute('SELECT profile_page FROM profiles WHERE username = ?', (username,))
    profile_page = cursor.fetchone()
    
    if not profile_page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    
    return HTMLResponse(content=profile_page[0], media_type="text/html")

# Endpoint to retrieve a profile photo
@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    # Retrieve the profile photo from the database
    cursor.execute('SELECT profile_photo FROM profiles WHERE username = ?', (username,))
    profile_photo = cursor.fetchone()
    
    if not profile_photo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile photo not found")
    
    return {"profile_photo": profile_photo[0]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)