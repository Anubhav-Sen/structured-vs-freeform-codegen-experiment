from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

# Define the request body model
class SongRequest(BaseModel):
    filename: str

# Directory where songs are stored
SONG_DIRECTORY = "/var/songs"

@app.post("/download", responses={
    200: {
        "description": "Successful streaming of the song.",
        "content": {
            "audio/mpeg": {
                "schema": {
                    "type": "string",
                    "format": "binary"
                }
            }
        }
    },
    404: {
        "description": "File does not exist"
    },
    400: {
        "description": "Invalid input"
    }
})
async def download_song(request: SongRequest):
    # Validate the filename
    if not request.filename or not isinstance(request.filename, str):
        raise HTTPException(status_code=400, detail="Invalid input")

    # Construct the full file path
    file_path = os.path.join(SONG_DIRECTORY, request.filename)

    # Check if the file exists
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File does not exist")

    # Read the file content
    with open(file_path, "rb") as file:
        content = file.read()

    return content

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)