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
        with open(file_location, "wb") as image_file:
            content = await file.read()
            image_file.write(content)

        return UploadResponse(id=image_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    try:
        file_location = os.path.join(UPLOAD_DIRECTORY, imageId)
        if not os.path.exists(file_location):
            raise HTTPException(status_code=404, detail="Image not found")

        # Get the content type of the file
        content_type = "image/jpeg"  # Default content type
        if imageId.endswith(".png"):
            content_type = "image/png"
        elif imageId.endswith(".gif"):
            content_type = "image/gif"

        with open(file_location, "rb") as image_file:
            return Response(content=image_file.read(), media_type=content_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)