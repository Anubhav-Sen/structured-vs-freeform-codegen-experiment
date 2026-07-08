from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
from typing import List, Optional

app = FastAPI()

class ProcessResponse(BaseModel):
    processId: int
    processString: str

class MonitorRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

@app.post("/monitor/commands", response_model=List[ProcessResponse])
async def monitor_commands(request: MonitorRequest):
    try:
        # Prepare the command to execute
        command = ["ps"] + (request.filter_flags.split() if request.filter_flags else []) + ["-eo", "pid,command"]
        
        # Execute the command
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        
        # Parse the output
        processes = []
        for line in result.stdout.splitlines()[1:]:  # Skip the header line
            parts = line.split(maxsplit=1)
            if len(parts) < 2:
                continue
            pid = int(parts[0])
            command_string = parts[1]
            
            # Check if the command matches the regex
            if re.search(request.command_regex, command_string):
                processes.append(ProcessResponse(processId=pid, processString=command_string))
        
        return processes

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="Error executing command")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)