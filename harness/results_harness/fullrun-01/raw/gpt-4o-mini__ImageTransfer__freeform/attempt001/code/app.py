from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import os
import uuid

app = FastAPI()
UPLOAD_DIRECTORY = "uploaded_images"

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

        # Read the image file and return it
        with open(file_location, "rb") as image_file:
            content = image_file.read()
            return Response(content=content, media_type="image/jpeg")  # Default to JPEG, adjust as needed
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)