from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import os
import mimetypes
import uuid

app = FastAPI()
UPLOAD_DIRECTORY = "uploads"

# Ensure the upload directory exists
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

class UploadResponse(BaseModel):
    id: str

@app.post("/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    try:
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        file_path = os.path.join(UPLOAD_DIRECTORY, image_id)

        # Determine the content type
        content_type = file.content_type or mimetypes.guess_type(file.filename)[0] or "application/octet-stream"

        # Save the file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Store the content type in a separate file
        with open(f"{file_path}.type", "w") as f:
            f.write(content_type)

        return UploadResponse(id=image_id)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    try:
        file_path = os.path.join(UPLOAD_DIRECTORY, imageId)
        type_file_path = f"{file_path}.type"

        # Check if the image exists
        if not os.path.exists(file_path) or not os.path.exists(type_file_path):
            raise HTTPException(status_code=404, detail="Image not found")

        # Read the content type
        with open(type_file_path, "r") as f:
            content_type = f.read().strip()

        # Read the image file
        with open(file_path, "rb") as f:
            image_data = f.read()

        return Response(content=image_data, media_type=content_type)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)