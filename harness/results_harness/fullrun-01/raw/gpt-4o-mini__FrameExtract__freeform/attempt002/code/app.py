from fastapi import FastAPI, UploadFile, Form, HTTPException
import subprocess
import os
import tempfile
from fastapi.responses import Response

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = Form(...)):
    # Create a temporary directory to store the uploaded video
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        
        # Save the uploaded video file
        with open(video_path, "wb") as buffer:
            buffer.write(await video.read())
        
        # Define the output frame path
        frame_path = os.path.join(temp_dir, f"frame_{frameNumber}.png")
        
        # Use ffmpeg to extract the specified frame
        command = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vsync", "vfr",
            frame_path
        ]
        
        # Run the command
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Check if the frame was extracted successfully
        if result.returncode != 0 or not os.path.exists(frame_path):
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")
        
        # Read the extracted frame
        with open(frame_path, "rb") as frame_file:
            frame_data = frame_file.read()
        
        # Return the frame as a binary response
        return Response(content=frame_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)