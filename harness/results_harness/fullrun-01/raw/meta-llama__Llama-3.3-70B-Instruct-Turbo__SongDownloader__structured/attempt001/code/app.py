from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

SONG_DIRECTORY = '/var/songs'

@app.post("/download")
async def download_song(song_request: SongRequest):
    filename = song_request.filename
    filepath = os.path.join(SONG_DIRECTORY, filename)
    
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="File does not exist")
    
    if not filename.endswith(('.mp3', '.wav', '.ogg')):
        raise HTTPException(status_code=400, detail="Invalid input")
    
    return FileResponse(filepath, media_type='audio/mpeg')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)