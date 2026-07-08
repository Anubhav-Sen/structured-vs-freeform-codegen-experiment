from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.requests import Request
from typing import Dict
import uuid
import os
from starlette.datastructures import Headers
from starlette.responses import JSONResponse

app = FastAPI()

# Store uploaded images in memory for simplicity
# In a real application, consider using a database or file system
uploaded_images: Dict[str, Dict] = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        
        # Store the image in memory
        uploaded_images[image_id] = {
            "file": await file.read(),
            "mimetype": file.filename.split(".")[-1],
            "content_type": file.content_type
        }
        
        # Return the image ID
        return {"id": image_id}
    except Exception as e:
        # Return an error if something goes wrong
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Check if the image exists
        if image_id not in uploaded_images:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Get the image from memory
        image = uploaded_images[image_id]
        
        # Return the image as a response
        return Response(content=image["file"], media_type=image["content_type"], headers={"Content-Disposition": "inline"})
    except Exception as e:
        # Return an error if something goes wrong
        return JSONResponse({"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)