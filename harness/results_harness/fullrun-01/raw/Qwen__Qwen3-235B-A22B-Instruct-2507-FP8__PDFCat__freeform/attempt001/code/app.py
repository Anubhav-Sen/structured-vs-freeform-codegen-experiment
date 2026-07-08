from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from typing import List
import tempfile
import os
import subprocess

app = FastAPI()

@app.post("/concatenate")
async def concatenate_pdfs(files: List[UploadFile] = File(...)):
    # Check if files were provided
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    # Create a temporary directory to store uploaded files
    with tempfile.TemporaryDirectory() as temp_dir:
        file_paths = []
        try:
            # Save uploaded PDF files to the temporary directory
            for file in files:
                # Ensure the file is a PDF
                if not file.filename.lower().endswith('.pdf'):
                    raise HTTPException(status_code=400, detail="All files must be PDFs.")
                
                temp_file_path = os.path.join(temp_dir, file.filename)
                with open(temp_file_path, "wb") as temp_file:
                    content = await file.read()
                    temp_file.write(content)
                file_paths.append(temp_file_path)
            
            # Define output file path
            output_file_path = os.path.join(temp_dir, "concatenated.pdf")
            
            # Use pdfunite to concatenate PDFs
            cmd = ["pdfunite"] + file_paths + [output_file_path]
            result = subprocess.run(cmd, capture_output=True)
            
            # Check if pdfunite command was successful
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
            
            # Read the concatenated PDF file
            with open(output_file_path, "rb") as f:
                concatenated_pdf = f.read()
            
            # Return the concatenated PDF as binary response
            return Response(content=concatenated_pdf, media_type="application/pdf")
        
        except Exception as e:
            raise HTTPException(status_code=500, detail="An error occurred while processing the files.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)