from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str, frameNumber: int, video: UploadFile = File(...)):
    # Save the uploaded video file
    video_path = f"/tmp/{videoFileName}"
    with open(video_path, "wb") as buffer:
        buffer.write(await video.read())

    # Define the output image path
    output_image_path = f"/tmp/frame_{frameNumber}.png"

    # Use ffmpeg to extract the specified frame
    command = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"select=eq(n\,{frameNumber})",
        "-vframes", "1",
        output_image_path
    ]

    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError:
        os.remove(video_path)
        raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

    # Check if the output image was created
    if not os.path.exists(output_image_path):
        os.remove(video_path)
        raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

    # Read the extracted image
    with open(output_image_path, "rb") as img_file:
        image_data = img_file.read()

    # Clean up temporary files
    os.remove(video_path)
    os.remove(output_image_path)

    return Response(content=image_data, media_type="image/png")