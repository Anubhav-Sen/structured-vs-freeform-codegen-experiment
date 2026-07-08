import os
import tempfile
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
import subprocess

app = FastAPI()

@app.post("/extract")
async def extract_frame(
    videoFileName: str = Form(...),
    frameNumber: int = Form(...),
    video: UploadFile = File(...)
):
    # Create a temporary directory to store the uploaded video
    with tempfile.TemporaryDirectory() as temp_dir:
        # Save the uploaded video to a temporary file
        video_path = os.path.join(temp_dir, videoFileName)
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)

        # Define output image path
        output_image_path = os.path.join(temp_dir, "extracted_frame.png")

        # Use ffmpeg to extract the specified frame
        # Calculate time position approximately: assuming 30 fps for estimation
        # We'll use the frame number to seek as close as possible
        # First, get the duration and frame count if needed, but we'll use frame-based extraction
        # Using -vf "select" to select the exact frame by index
        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            "-f", "image2",
            "-c:v", "png",
            output_image_path,
            "-y"  # Overwrite output file without asking
        ]

        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Check if the frame was extracted successfully
        if result.returncode != 0:
            # Check if the error is due to frame not found
            error_msg = result.stderr.decode()
            if "Invalid argument" in error_msg or "Output file is empty" in error_msg:
                raise HTTPException(
                    status_code=404,
                    detail=f"Frame at index {frameNumber} could not be found."
                )
            else:
                # For other ffmpeg errors
                raise HTTPException(
                    status_code=500,
                    detail="An error occurred while processing the video."
                )

        # Check if output image exists and is not empty
        if not os.path.exists(output_image_path) or os.path.getsize(output_image_path) == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Frame at index {frameNumber} could not be found."
            )

        # Read the extracted image
        with open(output_image_path, "rb") as img_file:
            image_data = img_file.read()

        # Return the image as binary response
        return Response(content=image_data, media_type="image/png")

# Run the server with uvicorn when script is executed
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)