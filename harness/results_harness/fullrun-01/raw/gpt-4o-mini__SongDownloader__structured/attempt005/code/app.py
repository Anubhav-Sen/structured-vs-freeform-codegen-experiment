from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from starlette.responses import Response
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

@app.post("/download")
async def download_song(song_request: SongRequest = Body(...)):
    file_path = os.path.join("/var/songs", song_request.filename)
    
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File does not exist")
    
    try:
        with open(file_path, "rb") as file:
            data = file.read()
            return Response(content=data, media_type="audio/mpeg")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)