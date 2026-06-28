from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import Response
from fastapi.exceptions import HTTPException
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

    # Create temporary files for images
    temp_image_files = []
    try:
        for image in images:
            temp_file_path = f"/tmp/{image.filename}"
            with open(temp_file_path, "wb") as buffer:
                buffer.write(await image.read())
            temp_image_files.append(temp_file_path)

        # Prepare the command for ImageMagick
        convert_command = ["convert"]
        convert_command.extend(temp_image_files)
        
        # Set the delay in hundredths of a second
        delay_hundredths = max(1, delay // 10)  # Ensure at least 1
        convert_command.append(f"-delay {delay_hundredths}")
        
        # Resize the images
        convert_command.append(f"-resize {targetSize}")
        
        # Append reversed images if requested
        if appendReverted:
            for image in reversed(temp_image_files):
                convert_command.append(image)

        # Output GIF file path
        output_gif_path = "/tmp/output.gif"
        convert_command.append(output_gif_path)

        # Execute the command
        subprocess.run(convert_command, check=True)

        # Read the generated GIF
        with open(output_gif_path, "rb") as gif_file:
            gif_data = gif_file.read()

        # Return the GIF as a response
        return Response(content=gif_data, media_type="image/gif")

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"ImageMagick error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")
    finally:
        # Clean up temporary files
        for temp_file in temp_image_files:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        if os.path.exists(output_gif_path):
            os.remove(output_gif_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)