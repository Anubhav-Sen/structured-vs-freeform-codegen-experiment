from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
import os

app = FastAPI()
SONGS_DIRECTORY = "/var/songs"

@app.post("/download")
async def download_song(filename: str):
    if not isinstance(filename, str) or not filename:
        raise HTTPException(status_code=400, detail="Invalid input")

    file_path = os.path.join(SONGS_DIRECTORY, filename)

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    with open(file_path, "rb") as file:
        content = file.read()
    
    return Response(content=content, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)