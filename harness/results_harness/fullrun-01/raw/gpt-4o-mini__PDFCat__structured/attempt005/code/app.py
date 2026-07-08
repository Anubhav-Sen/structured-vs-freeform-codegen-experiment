from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/concatenate", response_class=Response)
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    pdf_files = []
    
    for file in files:
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Invalid input or missing files.")
        
        # Create a temporary file to save the uploaded PDF
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        try:
            with temp_file as f:
                content = await file.read()
                f.write(content)
                pdf_files.append(temp_file.name)
        except Exception:
            raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
    
    # Define the output file name
    output_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    
    try:
        # Use pdfunite to concatenate the PDF files
        subprocess.run(["pdfunite"] + pdf_files + [output_file.name], check=True)
        
        # Read the concatenated PDF file
        with open(output_file.name, "rb") as f:
            pdf_content = f.read()
        
        return Response(content=pdf_content, media_type="application/pdf")
    
    except subprocess.CalledProcessError:
        raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
    
    finally:
        # Clean up temporary files
        for pdf_file in pdf_files:
            os.remove(pdf_file)
        os.remove(output_file.name)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)