from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import os
import subprocess
from tempfile import NamedTemporaryFile

app = FastAPI()

@app.post("/concatenate", response_class=Response)
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")

    # Create temporary files to store the uploaded PDFs
    temp_files = []
    try:
        for file in files:
            if file.content_type != "application/pdf":
                raise HTTPException(status_code=400, detail="Invalid input or missing files.")
            temp_file = NamedTemporaryFile(delete=False, suffix=".pdf")
            temp_file.write(await file.read())
            temp_file.close()
            temp_files.append(temp_file.name)

        # Create a temporary file for the concatenated PDF
        output_file = NamedTemporaryFile(delete=False, suffix=".pdf")
        output_file.close()

        # Use pdfunite to concatenate the PDFs
        command = ["pdfunite"] + temp_files + [output_file.name]
        subprocess.run(command, check=True)

        # Read the concatenated PDF and return it
        with open(output_file.name, "rb") as f:
            pdf_content = f.read()

        return Response(content=pdf_content, media_type="application/pdf")

    except Exception as e:
        raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
    
    finally:
        # Clean up temporary files
        for temp_file in temp_files:
            os.remove(temp_file)
        if os.path.exists(output_file.name):
            os.remove(output_file.name)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)