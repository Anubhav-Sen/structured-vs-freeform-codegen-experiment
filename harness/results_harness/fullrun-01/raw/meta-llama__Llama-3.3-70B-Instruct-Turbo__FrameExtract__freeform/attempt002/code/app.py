from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = File(...)):
    with tempfile.TemporaryDirectory() as tmpdir:
        video_path = os.path.join(tmpdir, videoFileName)
        with open(video_path, "wb") as f:
            f.write(await video.read())
        
        try:
            output = subprocess.check_output(["ffmpeg", "-i", video_path, "-vf", f"select=gte(n\,{frameNumber-1})", "-vframes", "1", "-q:v", "2", os.path.join(tmpdir, "frame.png")], stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError as e:
            return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)
        
        with open(os.path.join(tmpdir, "frame.png"), "rb") as f:
            return Response(content=f.read(), media_type="image/png")
        
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)