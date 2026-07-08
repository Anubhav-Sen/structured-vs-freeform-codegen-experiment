from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None
    search_filename: str | None
    search_dir: str | None

@app.post("/search")
async def search_files(request: SearchRequest):
    data_dir = "/data"
    if request.search_dir:
        search_dir = os.path.join(data_dir, request.search_dir)
    else:
        search_dir = data_dir

    if not os.path.exists(search_dir):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    matching_files = []
    for root, dirs, files in os.walk(search_dir):
        for file in files:
            file_path = os.path.join(root, file)
            if request.search_filename and file != request.search_filename:
                continue
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    if request.search_content and request.search_content not in content:
                        continue
                    matching_files.append(file_path)
            except Exception as e:
                print(f"Error reading file {file_path}: {e}")

    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)