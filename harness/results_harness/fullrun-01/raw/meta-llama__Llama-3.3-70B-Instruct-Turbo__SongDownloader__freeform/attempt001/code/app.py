from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

@app.post("/download")
async def download_song(song_request: SongRequest):
    filename = song_request.filename
    file_path = os.path.join("/var/songs", filename)
    
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    try:
        with open(file_path, "rb") as file:
            file_content = file.read()
            return Response(content=file_content, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)