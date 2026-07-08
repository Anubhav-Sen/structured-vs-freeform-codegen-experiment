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
    # Validate frameNumber is non-negative
    if frameNumber < 0:
        raise HTTPException(status_code=404, detail="Frame at index {} could not be found.".format(frameNumber))
    
    # Create a temporary directory to store uploaded video and extracted frame
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        output_image_path = os.path.join(temp_dir, "frame.png")
        
        # Save uploaded video to temporary file
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        # Use ffmpeg to extract the specific frame
        # select=eq(n\,<frameNumber>): selects frame with index equal to frameNumber (zero-based)
        # -vframes 1: ensures only one frame is output
        # This will fail if frameNumber is beyond the number of frames in the video
        ffmpeg_cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_image_path,
            "-y"  # Overwrite output file without asking
        ]
        
        result = subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Check if the output image was created and is valid
        if result.returncode != 0 or not os.path.exists(output_image_path) or os.path.getsize(output_image_path) == 0:
            raise HTTPException(status_code=404, detail="Frame at index {} could not be found.".format(frameNumber))
        
        # Read the extracted PNG image
        with open(output_image_path, "rb") as f:
            image_bytes = f.read()
    
    # Return the image as PNG
    return Response(content=image_bytes, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)