from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str = None
    search_filename: str = None
    search_dir: str = None

@app.post("/search")
async def search_files(request: SearchRequest):
    base_dir = "/data"
    search_dir = request.search_dir if request.search_dir else ""
    search_path = os.path.join(base_dir, search_dir)

    if not os.path.exists(search_path) or not os.path.isdir(search_path):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    matched_files = []

    for root, _, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            if request.search_filename and request.search_filename != file:
                continue
            
            if request.search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if request.search_content in content:
                            matched_files.append(file_path)
                except Exception:
                    continue
            else:
                matched_files.append(file_path)

            if request.search_filename and request.search_filename == file:
                matched_files.append(file_path)

    return {"files": matched_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)