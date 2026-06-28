from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.responses import Response
import os

app = FastAPI()

class SongRequest(BaseModel):
    filename: str

@app.post("/download")
async def download_song(request: SongRequest):
    file_path = os.path.join("/var/songs", request.filename)
    
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    with open(file_path, "rb") as file:
        data = file.read()
    
    return Response(content=data, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)