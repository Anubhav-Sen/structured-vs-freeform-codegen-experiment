import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response

app = FastAPI()

@app.post("/extract")
async def extract_frame(
    video: UploadFile = File(...),
    videoFileName: str = Form(...),
    frameNumber: int = Form(...)
):
    # Create a temporary directory to store uploaded video and output image
    with tempfile.TemporaryDirectory() as temp_dir:
        # Save uploaded video to temporary file
        input_path = os.path.join(temp_dir, videoFileName)
        with open(input_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        # Define output path for the extracted frame
        output_path = os.path.join(temp_dir, "output.png")
        
        # Build ffmpeg command
        cmd = [
            "ffmpeg",
            "-i", input_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_path,
            "-y"
        ]
        
        # Run ffmpeg
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Check if output file exists and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Frame at index {frameNumber} could not be found."
            )
        
        # Read the generated PNG file as bytes
        with open(output_path, "rb") as f:
            image_bytes = f.read()
        
        # Return the image bytes with image/png content type
        return Response(content=image_bytes, media_type="image/png")

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)