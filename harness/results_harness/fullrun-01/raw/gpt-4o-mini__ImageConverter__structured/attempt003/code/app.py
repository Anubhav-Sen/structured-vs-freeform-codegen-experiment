from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import Response
from fastapi.exceptions import HTTPException
import subprocess
import os
from typing import List

app = FastAPI()

@app.post("/create-gif", response_class=Response)
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    # Validate target size
    try:
        width, height = map(int, targetSize.split('x'))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid target size format. Use 'widthxheight'.")

    # Prepare image file paths
    image_paths = []
    for image in images:
        image_path = f"/tmp/{image.filename}"
        with open(image_path, "wb") as buffer:
            buffer.write(await image.read())
        image_paths.append(image_path)

    # Prepare the command for ImageMagick
    command = ["convert"]
    
    # Add images to the command
    command.extend(image_paths)

    # Set the delay in centiseconds (1 centisecond = 10 ms)
    centiseconds_delay = max(1, round(delay / 10))
    command.extend(["-delay", str(centiseconds_delay)])

    # Resize the GIF
    command.extend(["-resize", targetSize])

    # If appendReverted is true, add the reversed images
    if appendReverted:
        command.extend(image_paths[::-1])

    # Output GIF file path
    output_gif_path = "/tmp/output.gif"
    command.append(output_gif_path)

    # Execute the command
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError:
        raise HTTPException(status_code=500, detail="Error creating GIF.")

    # Read the generated GIF
    with open(output_gif_path, "rb") as gif_file:
        gif_data = gif_file.read()

    # Clean up temporary files
    for image_path in image_paths:
        os.remove(image_path)
    os.remove(output_gif_path)

    return Response(content=gif_data, media_type="image/gif")