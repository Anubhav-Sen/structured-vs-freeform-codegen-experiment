from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import os
from typing import List

app = FastAPI()

# Allow CORS for all origins (for testing purposes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/create-gif", response_class=JSONResponse)
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    try:
        # Create a temporary directory to store uploaded images
        os.makedirs("temp_images", exist_ok=True)
        
        # Save uploaded images to the temporary directory
        image_paths = []
        for image in images:
            image_path = f"temp_images/{image.filename}"
            with open(image_path, "wb") as buffer:
                buffer.write(await image.read())
            image_paths.append(image_path)

        # Prepare the command for ImageMagick
        gif_path = "output.gif"
        delay_hundredths = max(1, delay // 10)  # Convert milliseconds to hundredths of a second
        command = ["convert"] + image_paths + ["-delay", str(delay_hundredths), "-loop", "0", gif_path]

        # Execute the command
        subprocess.run(command, check=True)

        # If appendReverted is true, create a reversed version of the images
        if appendReverted:
            reversed_command = ["convert"] + list(reversed(image_paths)) + ["-delay", str(delay_hundredths), "-loop", "0", gif_path]
            subprocess.run(reversed_command, check=True)

        # Read the created GIF file
        with open(gif_path, "rb") as gif_file:
            gif_data = gif_file.read()

        # Clean up temporary files
        for image_path in image_paths:
            os.remove(image_path)
        os.remove(gif_path)
        os.rmdir("temp_images")

        return JSONResponse(content=gif_data, media_type="image/gif")

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)