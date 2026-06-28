from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
import os

app = FastAPI(
    title="SongDownloader",
    description="A simple webapp API for providing the songs stored on this server",
    version="1.0.11"
)

SONGS_DIRECTORY = "/var/songs"

@app.post("/download")
async def download_song(request: Request):
    try:
        body = await request.json()
        if not body or "filename" not in body:
            raise HTTPException(status_code=400, detail="Invalid input")
        
        filename = body["filename"]
        
        # Validate filename
        if not filename or not isinstance(filename, str):
            raise HTTPException(status_code=400, detail="Invalid input")
        
        # Security check: prevent directory traversal
        if ".." in filename:
            raise HTTPException(status_code=400, detail="Invalid input")
        
        file_path = os.path.join(SONGS_DIRECTORY, filename)
        
        # Check if file exists and is a file
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            raise HTTPException(status_code=404, detail="File does not exist")
        
        # Read file content
        with open(file_path, "rb") as file:
            content = file.read()
        
        return Response(
            content=content,
            media_type="audio/mpeg"
        )
        
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid input")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)