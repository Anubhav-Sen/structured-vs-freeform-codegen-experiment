from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import os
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
        file_location = os.path.join(UPLOAD_DIRECTORY, image_id)

        # Save the uploaded file
        with open(file_location, "wb") as f:
            f.write(await file.read())

        # Store the content type in a separate file
        with open(f"{file_location}.type", "w") as f:
            f.write(file.content_type)

        return UploadResponse(id=image_id)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    try:
        file_location = os.path.join(UPLOAD_DIRECTORY, imageId)
        type_file_location = f"{file_location}.type"

        # Check if the image file exists
        if not os.path.exists(file_location) or not os.path.exists(type_file_location):
            raise HTTPException(status_code=404, detail="Image not found")

        # Read the content type
        with open(type_file_location, "r") as f:
            content_type = f.read().strip()

        # Read the image file
        with open(file_location, "rb") as f:
            image_data = f.read()

        return Response(content=image_data, media_type=content_type)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)