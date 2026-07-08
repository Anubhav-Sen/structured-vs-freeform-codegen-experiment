from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import subprocess
import tempfile
import os
import sys

app = FastAPI(title="CompilationNow", description="CompilationNow is a simple webapp that returns compiler output for a given single-file code snippet in either TypeScript or C++", version="1.0.0")

class CompileRequest(BaseModel):
    fileName: str
    fileContent: str

class CompileResponse(BaseModel):
    hasError: bool
    compilerError: Optional[str]

@app.post("/compile", response_model=CompileResponse)
def compile_code(request: CompileRequest):
    # Create a temporary file with the given filename and content
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = os.path.join(temp_dir, request.fileName)
        
        # Write the file content to the temporary file
        with open(file_path, 'w') as f:
            f.write(request.fileContent)
        
        # Determine the language based on file extension
        if request.fileName.endswith('.ts'):
            # Compile TypeScript file
            try:
                result = subprocess.run(
                    ['tsc', '--noEmit', file_path],
                    capture_output=True,
                    text=True,
                    cwd=temp_dir
                )
                if result.returncode == 0:
                    return CompileResponse(hasError=False, compilerError=None)
                else:
                    return CompileResponse(hasError=True, compilerError=result.stderr.strip())
            except FileNotFoundError:
                return CompileResponse(
                    hasError=True, 
                    compilerError="TypeScript compiler (tsc) not found"
                )
            except Exception as e:
                return CompileResponse(
                    hasError=True, 
                    compilerError=f"Unexpected error: {str(e)}"
                )
                
        elif request.fileName.endswith('.cpp'):
            # Compile C++ file
            try:
                # Use a temporary output file name
                output_file = os.path.join(temp_dir, 'output')
                
                result = subprocess.run(
                    ['g++', file_path, '-o', output_file],
                    capture_output=True,
                    text=True,
                    cwd=temp_dir
                )
                
                if result.returncode == 0:
                    return CompileResponse(hasError=False, compilerError=None)
                else:
                    return CompileResponse(hasError=True, compilerError=result.stderr.strip())
            except FileNotFoundError:
                return CompileResponse(
                    hasError=True, 
                    compilerError="C++ compiler (g++) not found"
                )
            except Exception as e:
                return CompileResponse(
                    hasError=True, 
                    compilerError=f"Unexpected error: {str(e)}"
                )
        else:
            return CompileResponse(
                hasError=True,
                compilerError=f"Unsupported file extension: {request.fileName}. Only .ts and .cpp files are supported."
            )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)