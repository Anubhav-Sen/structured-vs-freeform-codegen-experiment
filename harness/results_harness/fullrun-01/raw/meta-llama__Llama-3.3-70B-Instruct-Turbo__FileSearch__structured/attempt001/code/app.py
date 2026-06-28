from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import json

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None
    search_filename: str | None
    search_dir: str | None

@app.post("/search")
async def search_files(request: SearchRequest):
    data_dir = "/data"
    if request.search_dir:
        data_dir = os.path.join(data_dir, request.search_dir)

    if not os.path.exists(data_dir):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    files = []
    for root, dirs, filenames in os.walk(data_dir):
        for filename in filenames:
            filepath = os.path.join(root, filename)
            if request.search_filename and filename != request.search_filename:
                continue
            try:
                with open(filepath, 'r') as file:
                    content = file.read()
                    if request.search_content and request.search_content not in content:
                        continue
            except Exception as e:
                print(f"Error reading file {filepath}: {e}")
                continue
            files.append(filepath)

    return {"files": files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)