from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import tempfile
import os
import shutil

app = FastAPI()

class CompileRequest(BaseModel):
    fileName: str
    fileContent: str

class CompileResponse(BaseModel):
    hasError: bool
    compilerError: str | None

@app.post("/compile", response_model=CompileResponse)
def compile_code(request: CompileRequest):
    # Determine language based on file extension
    if request.fileName.endswith(".ts"):
        return compile_typescript(request.fileContent)
    elif request.fileName.endswith(".cpp"):
        return compile_cpp(request.fileContent)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file extension. Only .ts and .cpp are supported.")

def compile_typescript(content: str) -> CompileResponse:
    # Create a temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = os.path.join(temp_dir, "temp.ts")
        
        # Write the content to a temporary file
        with open(file_path, "w") as f:
            f.write(content)
        
        # Run tsc compiler
        result = subprocess.run(
            ["tsc", file_path, "--noEmit"],
            capture_output=True,
            text=True,
            cwd=temp_dir
        )
        
        if result.returncode == 0:
            return CompileResponse(hasError=False, compilerError=None)
        else:
            return CompileResponse(hasError=True, compilerError=result.stderr.strip())

def compile_cpp(content: str) -> CompileResponse:
    # Create a temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = os.path.join(temp_dir, "temp.cpp")
        
        # Write the content to a temporary file
        with open(file_path, "w") as f:
            f.write(content)
        
        # Run g++ compiler
        result = subprocess.run(
            ["g++", file_path, "-o", os.path.join(temp_dir, "output")],
            capture_output=True,
            text=True,
            cwd=temp_dir
        )
        
        if result.returncode == 0:
            return CompileResponse(hasError=False, compilerError=None)
        else:
            return CompileResponse(hasError=True, compilerError=result.stderr.strip())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)