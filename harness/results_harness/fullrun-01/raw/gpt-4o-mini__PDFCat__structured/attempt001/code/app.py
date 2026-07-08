from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import os
import subprocess
from tempfile import NamedTemporaryFile

app = FastAPI()

@app.post("/concatenate", response_class=FileResponse)
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")

    # Create temporary files to store uploaded PDFs
    temp_files = []
    try:
        for file in files:
            if file.content_type != "application/pdf":
                raise HTTPException(status_code=400, detail="Invalid file type. Only PDF files are allowed.")
            temp_file = NamedTemporaryFile(delete=False, suffix=".pdf")
            temp_file.write(await file.read())
            temp_file.close()
            temp_files.append(temp_file.name)

        # Define the output file name
        output_file = NamedTemporaryFile(delete=False, suffix=".pdf")
        output_file.close()

        # Use pdfunite to concatenate the PDFs
        command = ["pdfunite"] + temp_files + [output_file.name]
        subprocess.run(command, check=True)

        return FileResponse(output_file.name, media_type='application/pdf', filename="concatenated.pdf")

    except subprocess.CalledProcessError:
        raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
    finally:
        # Clean up temporary files
        for temp_file in temp_files:
            os.remove(temp_file)
        if os.path.exists(output_file.name):
            os.remove(output_file.name)