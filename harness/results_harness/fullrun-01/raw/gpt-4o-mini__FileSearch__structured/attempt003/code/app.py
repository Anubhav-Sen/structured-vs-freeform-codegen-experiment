from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None = None
    search_filename: str | None = None
    search_dir: str | None = None

def search_files(base_dir: str, search_content: str | None, search_filename: str | None):
    matched_files = []
    
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and search_filename in file:
                matched_files.append(file_path)
            elif search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        if search_content in f.read():
                            matched_files.append(file_path)
                except Exception:
                    continue  # Skip files that can't be read
    return matched_files

@app.post("/search")
async def search(request: SearchRequest):
    base_dir = "/data"
    search_dir = request.search_dir if request.search_dir else ""
    full_search_path = os.path.join(base_dir, search_dir)

    if not os.path.exists(full_search_path):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    files = search_files(full_search_path, request.search_content, request.search_filename)
    return {"files": [os.path.abspath(file) for file in files if file.startswith(base_dir)]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)