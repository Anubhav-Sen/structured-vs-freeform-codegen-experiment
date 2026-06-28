from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
import os
import json

app = FastAPI()

SONGS_DIRECTORY = "/var/songs"

@app.post("/download")
async def download_song(request: Request):
    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    filename = body.get("filename")
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    # Validate filename to prevent directory traversal
    if ".." in filename or filename.startswith("/"):
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = os.path.join(SONGS_DIRECTORY, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        with open(file_path, "rb") as f:
            content = f.read()
    except (IOError, OSError):
        raise HTTPException(status_code=404, detail="File not found")

    return Response(content=content, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)