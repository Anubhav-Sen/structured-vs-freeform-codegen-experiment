from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

@app.post("/download")
async def download_song(request: SongRequest):
    # Validate the filename
    if not request.filename or not isinstance(request.filename, str):
        raise HTTPException(status_code=400, detail="Invalid input")

    # Define the path to the songs directory
    songs_directory = "/var/songs"
    file_path = os.path.join(songs_directory, request.filename)

    # Check if the file exists
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    # Read the file content
    with open(file_path, "rb") as file:
        content = file.read()

    # Return the file content with the appropriate media type
    return Response(content=content, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)