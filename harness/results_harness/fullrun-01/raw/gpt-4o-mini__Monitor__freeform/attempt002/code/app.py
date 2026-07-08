from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
from typing import List, Optional

app = FastAPI()

class MonitorRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

class ProcessInfo(BaseModel):
    processId: int
    processString: str

@app.post("/monitor/commands", response_model=List[ProcessInfo])
async def monitor_commands(request: MonitorRequest):
    command = ["ps"]
    
    if request.filter_flags:
        command.extend(request.filter_flags.split())
    
    try:
        # Execute the ps command
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        output = result.stdout
        
        # Parse the output
        processes = []
        for line in output.splitlines()[1:]:  # Skip the header line
            parts = line.split(None, 1)  # Split on the first whitespace
            if len(parts) < 2:
                continue
            pid = int(parts[0])
            cmd = parts[1]
            
            # Check if the command matches the regex
            if re.search(request.command_regex, cmd):
                processes.append(ProcessInfo(processId=pid, processString=cmd))
        
        return processes
    
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail={"code": e.returncode, "message": str(e)})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"code": 1, "message": str(e)})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)