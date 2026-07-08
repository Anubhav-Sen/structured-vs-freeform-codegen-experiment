from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from typing import List
import subprocess
import os

app = FastAPI()

@app.post("/create-gif")
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    # Validate targetSize format
    if 'x' not in targetSize:
        raise HTTPException(status_code=400, detail="Invalid targetSize format. Use 'widthxheight'.")

    width, height = targetSize.split('x')
    try:
        width = int(width)
        height = int(height)
    except ValueError:
        raise HTTPException(status_code=400, detail="Width and height must be integers.")

    # Save uploaded images to temporary files
    temp_image_files = []
    try:
        for image in images:
            temp_file_path = f"/tmp/{image.filename}"
            with open(temp_file_path, "wb") as buffer:
                buffer.write(await image.read())
            temp_image_files.append(temp_file_path)

        # Create the GIF command
        gif_file_path = "/tmp/output.gif"
        command = ["convert", "-delay", str(delay), "-resize", f"{width}x{height}"] + temp_image_files + [gif_file_path]

        # Append reversed images if requested
        if appendReverted:
            reversed_images = list(reversed(temp_image_files))
            command += reversed_images

        # Execute the command
        subprocess.run(command, check=True)

        # Read the created GIF
        with open(gif_file_path, "rb") as gif_file:
            gif_data = gif_file.read()

        return Response(content=gif_data, media_type="image/gif")

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"Error creating GIF: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
    finally:
        # Clean up temporary files
        for temp_file in temp_image_files:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        if os.path.exists(gif_file_path):
            os.remove(gif_file_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)