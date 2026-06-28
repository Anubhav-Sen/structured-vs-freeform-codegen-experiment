import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from typing import Annotated

app = FastAPI()

@app.post("/extract")
async def extract_frame(
    videoFileName: Annotated[str, Form()],
    frameNumber: Annotated[int, Form()],
    video: Annotated[UploadFile, File()]
):
    # Create a temporary directory to store the uploaded video
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        
        # Save the uploaded video file
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        # Define output image path
        output_image_path = os.path.join(temp_dir, "extracted_frame.png")
        
        # Use ffmpeg to extract the specified frame
        # -vf "select=eq(n,frameNumber)" selects the frame by index (0-based)
        # -vframes 1 ensures only one frame is extracted
        try:
            result = subprocess.run(
                [
                    "ffmpeg",
                    "-i", video_path,
                    "-vf", f"select=eq(n,{frameNumber})",
                    "-vframes", "1",
                    output_image_path,
                    "-y"  # Overwrite output file if it exists
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Check if the frame was extracted successfully
            if result.returncode != 0:
                raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")
            
            # Check if output image was created
            if not os.path.exists(output_image_path):
                raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")
            
            # Read the extracted image
            with open(output_image_path, "rb") as img_f:
                image_data = img_f.read()
            
            # Return the image as binary PNG data
            return Response(content=image_data, media_type="image/png")
        
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)