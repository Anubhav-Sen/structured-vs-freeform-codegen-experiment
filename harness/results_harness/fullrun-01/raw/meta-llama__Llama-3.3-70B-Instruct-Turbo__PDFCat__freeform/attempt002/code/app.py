from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/concatenate")
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")

    # Create a temporary directory to store the uploaded files
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Save the uploaded files to the temporary directory
        file_paths = []
        for i, file in enumerate(files):
            if not file.filename.endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Only PDF files are supported.")
            file_path = os.path.join(tmp_dir, f"file_{i}.pdf")
            with open(file_path, "wb") as f:
                f.write(await file.read())
            file_paths.append(file_path)

        # Concatenate the PDF files using pdfunite
        output_file_path = os.path.join(tmp_dir, "output.pdf")
        try:
            subprocess.run(["pdfunite"] + file_paths + [output_file_path], check=True)
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail="An error occurred while processing the files.") from e

        # Read the concatenated PDF file and return it as a response
        with open(output_file_path, "rb") as f:
            pdf_bytes = f.read()
        return Response(content=pdf_bytes, media_type="application/pdf")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)