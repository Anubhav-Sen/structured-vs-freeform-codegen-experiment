from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
import subprocess
import os
import tempfile

app = FastAPI()

class CompilationRequest(BaseModel):
    fileName: str
    fileContent: str

@app.post("/compile")
async def compile_code(request: CompilationRequest):
    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = os.path.join(tmpdir, request.fileName)
        with open(file_path, "w") as f:
            f.write(request.fileContent)

        if request.fileName.endswith(".ts"):
            try:
                subprocess.check_output(["tsc", file_path], stderr=subprocess.STDOUT)
                return {"hasError": False, "compilerError": None}
            except subprocess.CalledProcessError as e:
                return {"hasError": True, "compilerError": e.output.decode("utf-8")}
        elif request.fileName.endswith(".cpp"):
            try:
                subprocess.check_output(["g++", "-c", file_path], stderr=subprocess.STDOUT)
                return {"hasError": False, "compilerError": None}
            except subprocess.CalledProcessError as e:
                return {"hasError": True, "compilerError": e.output.decode("utf-8")}
        else:
            return {"hasError": True, "compilerError": "Unsupported file type"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)