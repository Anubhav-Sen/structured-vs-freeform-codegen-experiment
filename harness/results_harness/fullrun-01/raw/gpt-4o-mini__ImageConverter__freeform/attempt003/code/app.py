from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import Response
from fastapi.exceptions import HTTPException
import subprocess
import os
from typing import List, Optional

app = FastAPI()

@app.post("/create-gif")
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: Optional[int] = Form(10),
    appendReverted: Optional[bool] = Form(False)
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

    # Prepare image files for ImageMagick
    image_files = []
    try:
        for image in images:
            image_path = f"/tmp/{image.filename}"
            with open(image_path, "wb") as buffer:
                buffer.write(await image.read())
            image_files.append(image_path)

        # If appendReverted is true, add reversed images
        if appendReverted:
            for image_path in reversed(image_files):
                image_files.append(image_path)

        # Prepare the command for ImageMagick
        delay_centi_seconds = max(1, delay // 10)  # Convert milliseconds to centiseconds
        command = ["convert"] + image_files + ["-delay", str(delay_centi_seconds), "-loop", "0", "/tmp/output.gif"]

        # Execute the command
        subprocess.run(command, check=True)

        # Read the generated GIF
        with open("/tmp/output.gif", "rb") as gif_file:
            gif_data = gif_file.read()

        # Clean up temporary files
        for image_path in image_files:
            os.remove(image_path)
        os.remove("/tmp/output.gif")

        return Response(content=gif_data, media_type="image/gif")

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"ImageMagick error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")