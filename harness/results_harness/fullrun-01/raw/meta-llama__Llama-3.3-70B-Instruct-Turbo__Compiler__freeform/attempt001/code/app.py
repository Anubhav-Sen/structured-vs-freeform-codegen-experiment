from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import tempfile
import os

app = FastAPI()

class CompilationRequest(BaseModel):
    fileName: str
    fileContent: str

class CompilationResponse(BaseModel):
    hasError: bool
    compilerError: str | None

@app.post("/compile", response_model=CompilationResponse)
async def compile_code(request: CompilationRequest):
    file_name = request.fileName
    file_content = request.fileContent

    if file_name.endswith(".ts"):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_file = os.path.join(tmp_dir, file_name)
            with open(tmp_file, "w") as f:
                f.write(file_content)

            try:
                output = subprocess.check_output(["tsc", tmp_file], stderr=subprocess.STDOUT)
                return CompilationResponse(hasError=False, compilerError=None)
            except subprocess.CalledProcessError as e:
                error_message = e.output.decode("utf-8")
                return CompilationResponse(hasError=True, compilerError=error_message)

    elif file_name.endswith(".cpp"):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_file = os.path.join(tmp_dir, file_name)
            with open(tmp_file, "w") as f:
                f.write(file_content)

            try:
                output = subprocess.check_output(["g++", "-c", tmp_file], stderr=subprocess.STDOUT)
                return CompilationResponse(hasError=False, compilerError=None)
            except subprocess.CalledProcessError as e:
                error_message = e.output.decode("utf-8")
                return CompilationResponse(hasError=True, compilerError=error_message)

    else:
        raise HTTPException(status_code=400, detail="Unsupported file type")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)