from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import tempfile
import os
import subprocess
import uuid

app = FastAPI(
    title="PDF Concatenation Service",
    description="A service that concatenates multiple PDF files into a single PDF.",
    version="1.0.0"
)

@app.post("/concatenate")
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    # Validate that all files are PDFs (basic check via content-type)
    for file in files:
        if not file.content_type == "application/pdf":
            raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    # Create a temporary directory to store uploaded files
    with tempfile.TemporaryDirectory() as temp_dir:
        file_paths = []
        output_path = os.path.join(temp_dir, "concatenated.pdf")
        
        try:
            # Save uploaded files to the temporary directory
            for file in files:
                file_path = os.path.join(temp_dir, f"{uuid.uuid4()}.pdf")
                with open(file_path, "wb") as buffer:
                    content = await file.read()
                    buffer.write(content)
                file_paths.append(file_path)
            
            # Use pdfunite to concatenate PDFs
            result = subprocess.run(
                ["pdfunite"] + file_paths + [output_path],
                capture_output=True
            )
            
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
            
            # Read the concatenated PDF
            with open(output_path, "rb") as f:
                concatenated_pdf = f.read()
            
            return Response(content=concatenated_pdf, media_type="application/pdf")
        
        except Exception as e:
            raise HTTPException(status_code=500, detail="An error occurred while processing the files.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)