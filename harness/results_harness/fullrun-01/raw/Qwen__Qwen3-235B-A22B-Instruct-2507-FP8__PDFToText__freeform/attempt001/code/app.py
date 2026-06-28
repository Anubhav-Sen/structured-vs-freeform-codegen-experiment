import subprocess
import tempfile
import os
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

app = FastAPI()

class ErrorResponse(BaseModel):
    error: str

@app.post("/convert", response_class=PlainTextResponse, responses={500: {"model": ErrorResponse}, 400: {"model": ErrorResponse}})
async def convert_pdf_to_text(file: UploadFile = File(...)):
    # Validate that the uploaded file is a PDF
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Create a temporary file to save the uploaded PDF
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
        try:
            # Write the uploaded PDF content to the temporary file
            content = await file.read()
            temp_pdf.write(content)
            temp_pdf_path = temp_pdf.name

            # Use pdftotext to extract text from the PDF
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as temp_txt:
                temp_txt_path = temp_txt.name

            # Run pdftotext command
            result = subprocess.run(
                ["pdftotext", temp_pdf_path, temp_txt_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            # Check if pdftotext command was successful
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail=f"Failed to convert PDF to text: {result.stderr.decode()}")

            # Read the extracted text
            with open(temp_txt_path, "r", encoding="utf-8") as f:
                text = f.read()

            return PlainTextResponse(content=text)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
        
        finally:
            # Clean up temporary files
            if os.path.exists(temp_pdf_path):
                os.unlink(temp_pdf_path)
            if 'temp_txt_path' in locals() and os.path.exists(temp_txt_path):
                os.unlink(temp_txt_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)