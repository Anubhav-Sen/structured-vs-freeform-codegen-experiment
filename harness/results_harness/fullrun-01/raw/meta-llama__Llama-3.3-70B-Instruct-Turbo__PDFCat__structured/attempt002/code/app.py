from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import subprocess
import os
import tempfile

app = FastAPI()

class ConcatenateRequest(BaseModel):
    files: list[UploadFile]

@app.post("/concatenate")
async def concatenate(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    # Create a temporary directory to store the uploaded files
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Save the uploaded files to the temporary directory
        file_paths = []
        for file in files:
            if not file.filename.endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Only PDF files are supported")
            file_path = os.path.join(tmp_dir, file.filename)
            with open(file_path, "wb") as f:
                f.write(await file.read())
            file_paths.append(file_path)

        # Concatenate the PDF files using pdfunite
        output_file_path = os.path.join(tmp_dir, "concatenated.pdf")
        try:
            subprocess.run(["pdfunite"] + file_paths + [output_file_path], check=True)
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail="Failed to concatenate PDF files")

        # Read the concatenated PDF file and return it as a response
        with open(output_file_path, "rb") as f:
            concatenated_pdf = f.read()

    return Response(content=concatenated_pdf, media_type="application/pdf")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)