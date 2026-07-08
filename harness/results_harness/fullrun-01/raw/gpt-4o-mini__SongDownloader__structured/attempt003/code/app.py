from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

@app.post("/download", response_class=None)
async def download_song(request: SongRequest):
    # Validate the filename
    if not request.filename or not isinstance(request.filename, str):
        raise HTTPException(status_code=400, detail="Invalid input")

    # Define the path to the songs directory
    song_path = os.path.join("/var/songs", request.filename)

    # Check if the file exists
    if not os.path.isfile(song_path):
        raise HTTPException(status_code=404, detail="File does not exist")

    # Read the file and return its content
    with open(song_path, "rb") as song_file:
        content = song_file.read()
        return Response(content=content, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)