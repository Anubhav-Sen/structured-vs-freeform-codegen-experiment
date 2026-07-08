import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response

app = FastAPI()

@app.post("/extract")
async def extract_frame(
    videoFileName: str = Form(...),
    frameNumber: int = Form(...),
    video: UploadFile = File(...)
):
    # Validate frameNumber is non-negative
    if frameNumber < 0:
        raise HTTPException(status_code=404, detail="Frame at index {} could not be found.".format(frameNumber))
    
    # Create a temporary directory to store uploaded video and output frame
    with tempfile.TemporaryDirectory() as temp_dir:
        # Define file paths
        video_path = os.path.join(temp_dir, "input_video")
        output_path = os.path.join(temp_dir, "output_frame.png")
        
        # Save uploaded video to disk
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        # Build ffmpeg command
        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_path,
            "-y"
        ]
        
        # Run ffmpeg
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Check if output file exists and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            raise HTTPException(status_code=404, detail="Frame at index {} could not be found.".format(frameNumber))
        
        # Read the generated PNG file
        with open(output_path, "rb") as f:
            png_bytes = f.read()
    
    # Return the PNG image as binary response
    return Response(content=png_bytes, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)