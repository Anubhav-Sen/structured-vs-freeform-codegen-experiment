from fastapi import FastAPI, UploadFile, Form, HTTPException
import subprocess
import os
from tempfile import NamedTemporaryFile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = Form(...)):
    # Create a temporary file to save the uploaded video
    with NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
        temp_video.write(await video.read())
        temp_video_path = temp_video.name

    # Create a temporary file for the output frame
    with NamedTemporaryFile(delete=False, suffix=".png") as temp_frame:
        temp_frame_path = temp_frame.name

    # Construct the ffmpeg command to extract the specified frame
    command = [
        "ffmpeg",
        "-i", temp_video_path,
        "-vf", f"select=eq(n\\,{frameNumber})",
        "-vsync", "vfr",
        temp_frame_path
    ]

    # Execute the command
    process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # Check if the frame was extracted successfully
    if process.returncode != 0 or not os.path.exists(temp_frame_path):
        os.remove(temp_video_path)
        raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

    # Read the extracted frame
    with open(temp_frame_path, "rb") as frame_file:
        frame_data = frame_file.read()

    # Clean up temporary files
    os.remove(temp_video_path)
    os.remove(temp_frame_path)

    return frame_data

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)