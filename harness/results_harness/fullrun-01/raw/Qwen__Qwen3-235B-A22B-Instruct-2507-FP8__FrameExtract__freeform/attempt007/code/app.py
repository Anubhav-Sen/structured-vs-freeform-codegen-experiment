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
    # Create a temporary directory to store uploaded video and output frame
    with tempfile.TemporaryDirectory() as temp_dir:
        # Define file paths
        input_video_path = os.path.join(temp_dir, "input_video")
        output_frame_path = os.path.join(temp_dir, "output_frame.png")

        # Save uploaded video to disk
        with open(input_video_path, "wb") as f:
            content = await video.read()
            f.write(content)

        # Build ffmpeg command
        cmd = [
            "ffmpeg",
            "-i", input_video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_frame_path,
            "-y"
        ]

        # Run ffmpeg
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Check if output file exists and is not empty
        if not os.path.exists(output_frame_path) or os.path.getsize(output_frame_path) == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Frame at index {frameNumber} could not be found."
            )

        # Read the generated PNG file as binary
        with open(output_frame_path, "rb") as f:
            png_bytes = f.read()

        # Return the PNG image
        return Response(content=png_bytes, media_type="image/png")

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)