from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import tempfile
import os

app = FastAPI()

class ErrorResponse(BaseModel):
    error: str

@app.post("/convert")
async def convert_pdf_to_text(file: UploadFile = File(...)):
    try:
        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            # Save the uploaded file to the temporary file
            with open(tmp.name, "wb") as f:
                f.write(await file.read())
            # Use pdftotext to extract the text from the PDF
            text = subprocess.check_output(["pdftotext", tmp.name, "-"]).decode("utf-8")
            # Remove the temporary file
            os.remove(tmp.name)
            # Return the extracted text
            return text
    except Exception as e:
        # If an error occurs during the conversion process, return a 500 status code
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)