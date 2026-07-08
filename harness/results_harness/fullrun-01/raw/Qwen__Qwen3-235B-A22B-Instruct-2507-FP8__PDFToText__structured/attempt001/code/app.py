import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse

app = FastAPI(
    title="PDF to Text Converter API",
    description="A simple API to convert PDF files to Text format.",
    version="1.0.0"
)

@app.post(
    "/convert",
    summary="Convert a PDF file to Text",
    description="Upload a PDF file to convert it into Text format.",
    response_class=PlainTextResponse,
    responses={
        200: {
            "description": "Successfully converted PDF to text",
            "content": {
                "text/plain": {
                    "schema": {
                        "type": "string",
                        "description": "The converted text content."
                    }
                }
            }
        },
        400: {"description": "Bad Request - Invalid input or missing file"},
        500: {"description": "Internal Server Error - Conversion failed"}
    }
)
async def convert_pdf_to_text(file: UploadFile = File(...)):
    # Validate that the uploaded file is a PDF
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Create a temporary file to save the uploaded PDF
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
        try:
            # Write the uploaded content to the temporary file
            content = await file.read()
            temp_pdf.write(content)
            temp_pdf_path = temp_pdf.name

            # Use pdftotext to extract text from the PDF
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as temp_txt:
                temp_txt_path = temp_txt.name

            # Run pdftotext command
            result = subprocess.run(
                ["pdftotext", temp_pdf_path, temp_txt_path],
                capture_output=True,
                text=True
            )

            # Check if the conversion was successful
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail=f"Conversion failed: {result.stderr}")

            # Read the converted text
            with open(temp_txt_path, "r", encoding="utf-8") as f:
                text_content = f.read()

            return PlainTextResponse(content=text_content)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
        
        finally:
            # Clean up temporary files
            if os.path.exists(temp_pdf_path):
                os.unlink(temp_pdf_path)
            if 'temp_txt_path' in locals() and os.path.exists(temp_txt_path):
                os.unlink(temp_txt_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)