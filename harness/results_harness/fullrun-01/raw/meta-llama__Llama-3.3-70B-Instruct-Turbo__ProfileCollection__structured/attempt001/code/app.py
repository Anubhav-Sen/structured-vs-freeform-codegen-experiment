import os
import sqlite3
from fastapi import FastAPI, File, UploadFile, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

# Create the database if it doesn't exist
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the profiles table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS profiles
    (username TEXT PRIMARY KEY, profile_page TEXT, profile_photo BLOB)
''')
conn.commit()

# Define the FastAPI app
app = FastAPI()

# Define a Pydantic model for the profile
class Profile(BaseModel):
    username: str
    profile_page: str
    profile_photo: bytes

# Define the endpoint to add a new profile
@app.post("/add_profile")
async def add_profile(username: str, profile_page: str = File(...), profile_photo: UploadFile = File(...)):
    # Check if the profile already exists
    cursor.execute('SELECT * FROM profiles WHERE username = ?', (username,))
    if cursor.fetchone():
        raise HTTPException(status_code=403, detail="Profile already exists")

    # Check if the profile photo is a PNG
    if profile_photo.filename.split('.')[-1].lower() != 'png':
        raise HTTPException(status_code=400, detail="Invalid profile photo format")

    # Read the profile photo
    profile_photo_bytes = await profile_photo.read()

    # Insert the profile into the database
    cursor.execute('INSERT INTO profiles VALUES (?, ?, ?)', (username, profile_page, profile_photo_bytes))
    conn.commit()

    return {"message": "Profile created successfully"}, 201

# Define the endpoint to get a user profile
@app.get("/profile/{username}")
async def get_profile(username: str):
    # Retrieve the profile from the database
    cursor.execute('SELECT profile_page FROM profiles WHERE username = ?', (username,))
    profile_page = cursor.fetchone()

    # If the profile doesn't exist, return a 404
    if not profile_page:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Return the profile page as HTML
    return HTMLResponse(content=profile_page[0], status_code=200)

# Define the endpoint to get a user profile photo
@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    # Retrieve the profile photo from the database
    cursor.execute('SELECT profile_photo FROM profiles WHERE username = ?', (username,))
    profile_photo = cursor.fetchone()

    # If the profile photo doesn't exist, return a 404
    if not profile_photo:
        raise HTTPException(status_code=404, detail="Profile photo not found")

    # Return the profile photo as a PNG
    return Response(content=profile_photo[0], media_type="image/png", status_code=200)

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)