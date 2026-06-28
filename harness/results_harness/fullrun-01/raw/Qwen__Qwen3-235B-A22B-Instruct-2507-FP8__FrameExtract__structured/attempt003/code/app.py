import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
import uvicorn

app = FastAPI(title="FrameExtract", description="A simple webapp to extract a specific frame from an uploaded video", version="1.0.0")

@app.post("/extract", 
          summary="Attempt to extract the frame at the specified index from the user-uploaded video",
          responses={
              200: {
                  "description": "The extracted image if it was possible to extract the image",
                  "content": {"image/png": {}}
              },
              404: {
                  "description": "Frame not found at the specified index.",
                  "content": {
                      "application/json": {
                          "schema": {
                              "type": "object",
                              "properties": {
                                  "error": {
                                      "type": "string",
                                      "example": "Frame at index 132 could not be found."
                                  }
                              }
                          }
                      }
                  }
              }
          })
async def extract_frame(
    videoFileName: str = Form(...),
    frameNumber: int = Form(...),
    video: UploadFile = File(...)
):
    # Create a temporary directory to store uploaded video and extracted frame
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        output_image_path = os.path.join(temp_dir, "frame.png")
        
        # Save uploaded video to temporary file
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)
        
        # Use ffmpeg to extract the specified frame
        # First, get the total number of frames to validate frameNumber
        result = subprocess.run([
            "ffprobe", 
            "-v", "error", 
            "-select_streams", "v:0", 
            "-count_packets", 
            "-show_entries", "stream=nb_read_packets", 
            "-of", "csv=p=0", 
            video_path
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            raise HTTPException(status_code=404, detail="Could not read video file")
        
        try:
            total_frames = int(result.stdout.strip())
            if frameNumber < 0 or frameNumber >= total_frames:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Frame at index {frameNumber} could not be found."
                )
        except ValueError:
            # If ffprobe didn't return a valid number, we'll try to extract anyway
            pass
        
        # Calculate time position for the frame (using fps)
        # Get video FPS
        result = subprocess.run([
            "ffprobe", 
            "-v", "error", 
            "-select_streams", "v:0", 
            "-show_entries", "stream=r_frame_rate", 
            "-of", "csv=p=0", 
            video_path
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            raise HTTPException(status_code=404, detail="Could not determine video frame rate")
        
        try:
            fps_str = result.stdout.strip()
            # fps_str might be like "30/1" or "29.97"
            if '/' in fps_str:
                numerator, denominator = fps_str.split('/')
                fps = float(numerator) / float(denominator)
            else:
                fps = float(fps_str)
            
            # Calculate time in seconds
            time_sec = frameNumber / fps
            
            # Extract frame at specified time
            result = subprocess.run([
                "ffmpeg",
                "-ss", str(time_sec),
                "-i", video_path,
                "-vframes", "1",
                "-f", "image2",
                "-y",  # Overwrite output file
                output_image_path
            ], capture_output=True, text=True)
            
            if result.returncode != 0 or not os.path.exists(output_image_path):
                raise HTTPException(
                    status_code=404, 
                    detail=f"Frame at index {frameNumber} could not be extracted."
                )
                
            # Read the extracted image
            with open(output_image_path, "rb") as f:
                image_data = f.read()
                
            return Response(content=image_data, media_type="image/png")
            
        except Exception as e:
            raise HTTPException(
                status_code=404, 
                detail=f"Frame at index {frameNumber} could not be extracted."
            )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)