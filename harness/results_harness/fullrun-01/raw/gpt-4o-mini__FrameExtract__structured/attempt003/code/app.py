from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract", response_class=Response)
async def extract_frame(videoFileName: str, frameNumber: int, video: UploadFile = File(...)):
    # Create a temporary directory to store the uploaded video and extracted frame
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        
        # Save the uploaded video file
        with open(video_path, "wb") as f:
            f.write(await video.read())
        
        # Prepare the output path for the extracted frame
        output_frame_path = os.path.join(temp_dir, "extracted_frame.png")
        
        # Run ffmpeg command to extract the specified frame
        command = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_frame_path
        ]
        
        # Execute the command
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Check if the frame was extracted successfully
        if result.returncode != 0 or not os.path.exists(output_frame_path):
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")
        
        # Read the extracted frame and return it as a response
        with open(output_frame_path, "rb") as img_file:
            return Response(content=img_file.read(), media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)