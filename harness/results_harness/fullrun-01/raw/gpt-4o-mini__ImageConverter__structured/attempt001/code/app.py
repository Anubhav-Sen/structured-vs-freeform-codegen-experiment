from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
from typing import List
import subprocess
import os

app = FastAPI()

@app.post("/create-gif", response_class=Response)
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    # Create a temporary directory to store uploaded images
    os.makedirs("temp_images", exist_ok=True)
    
    image_paths = []
    try:
        # Save uploaded images to the temporary directory
        for image in images:
            image_path = f"temp_images/{image.filename}"
            with open(image_path, "wb") as buffer:
                buffer.write(await image.read())
            image_paths.append(image_path)

        # Prepare the command for ImageMagick
        gif_path = "output.gif"
        command = ["convert", "-delay", str(delay), "-resize", targetSize] + image_paths + [gif_path]

        # Append reversed images if requested
        if appendReverted:
            reversed_images = image_paths[::-1]
            command += reversed_images

        # Execute the command
        subprocess.run(command, check=True)

        # Read the created GIF
        with open(gif_path, "rb") as gif_file:
            gif_data = gif_file.read()

        return Response(content=gif_data, media_type="image/gif")

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="Error creating GIF")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        # Clean up temporary images
        for image_path in image_paths:
            os.remove(image_path)
        if os.path.exists(gif_path):
            os.remove(gif_path)
        os.rmdir("temp_images")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)