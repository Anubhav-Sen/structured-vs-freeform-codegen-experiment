from fastapi import FastAPI, UploadFile, Form, HTTPException
import subprocess
import os
from fastapi.responses import Response

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = Form(...)):
    # Save the uploaded video file temporarily
    video_path = f"/tmp/{videoFileName}"
    with open(video_path, "wb") as buffer:
        buffer.write(await video.read())

    # Prepare the output path for the extracted frame
    output_path = f"/tmp/frame_{frameNumber}.png"

    # Use ffmpeg to extract the specified frame
    command = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"select=eq(n\\,{frameNumber})",
        "-vframes", "1",
        output_path
    ]

    # Execute the command
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # Check if the frame was extracted successfully
    if result.returncode != 0 or not os.path.exists(output_path):
        os.remove(video_path)
        raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

    # Read the extracted frame
    with open(output_path, "rb") as frame_file:
        frame_data = frame_file.read()

    # Clean up temporary files
    os.remove(video_path)
    os.remove(output_path)

    # Return the extracted frame as a PNG image
    return Response(content=frame_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)