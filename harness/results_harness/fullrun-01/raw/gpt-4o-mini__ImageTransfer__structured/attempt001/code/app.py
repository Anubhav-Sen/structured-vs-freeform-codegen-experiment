from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import os
import uuid

app = FastAPI()

# Directory to store uploaded images
UPLOAD_DIRECTORY = "uploads"

# Ensure the upload directory exists
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        file_location = os.path.join(UPLOAD_DIRECTORY, f"{image_id}_{file.filename}")

        # Save the uploaded file
        with open(file_location, "wb") as f:
            content = await file.read()
            f.write(content)

        return {"id": image_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{imageId}")
async def share_image(imageId: str):
    try:
        # Find the image file
        image_files = [f for f in os.listdir(UPLOAD_DIRECTORY) if f.startswith(imageId)]
        if not image_files:
            raise HTTPException(status_code=404, detail="Image not found")

        image_file_path = os.path.join(UPLOAD_DIRECTORY, image_files[0])
        return FileResponse(image_file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)