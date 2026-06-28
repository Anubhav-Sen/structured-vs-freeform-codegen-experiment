from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import subprocess
import tempfile
import os

app = FastAPI()

class ConcatenateRequest(BaseModel):
    files: list[UploadFile]

@app.post("/concatenate")
async def concatenate(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    temp_dir = tempfile.mkdtemp()
    file_paths = []
    for i, file in enumerate(files):
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        file_path = os.path.join(temp_dir, f"file_{i}.pdf")
        with open(file_path, "wb") as f:
            f.write(await file.read())
        file_paths.append(file_path)

    output_file_path = os.path.join(temp_dir, "output.pdf")
    command = ["pdfunite"] + file_paths + [output_file_path]
    subprocess.run(command, check=True)

    with open(output_file_path, "rb") as f:
        output_bytes = f.read()

    return Response(content=output_bytes, media_type="application/pdf")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)