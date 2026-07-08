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
    search_dir = request.search_dir if request.search_dir else ""
    search_content = request.search_content
    search_filename = request.search_filename

    base_path = "/data"
    search_path = os.path.join(base_path, search_dir)

    if not os.path.exists(search_path):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    matched_files = []

    for root, dirs, files in os.walk(search_path):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and search_filename not in file:
                continue
            
            if search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if search_content in content:
                            matched_files.append(file_path)
                except Exception:
                    continue
            else:
                matched_files.append(file_path)

    # Filter matched files by filename if specified
    if search_filename:
        matched_files = [f for f in matched_files if search_filename in os.path.basename(f)]

    # Return absolute paths starting with /data/
    matched_files = [os.path.relpath(f, base_path) for f in matched_files]
    matched_files = [os.path.join(base_path, f) for f in matched_files]

    return {"files": matched_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)