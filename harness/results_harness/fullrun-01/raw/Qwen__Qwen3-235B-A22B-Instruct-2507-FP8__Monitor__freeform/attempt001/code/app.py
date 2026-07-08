from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
import json

app = FastAPI()

class MonitorRequest(BaseModel):
    filter_flags: str = ""
    command_regex: str

@app.post("/monitor/commands")
async def monitor_commands(request: MonitorRequest):
    try:
        # Build the ps command
        ps_cmd = ["ps"]
        
        # Add filter flags if provided
        if request.filter_flags:
            # Split the flags while preserving quoted arguments
            import shlex
            flags = shlex.split(request.filter_flags)
            ps_cmd.extend(flags)
        else:
            # Default to showing all processes with full format
            ps_cmd.extend(["-eo", "pid,command"])
        
        # Execute the ps command
        result = subprocess.run(ps_cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail={
                    "code": 500,
                    "message": f"Failed to execute ps command: {result.stderr}"
                }
            )
        
        # Parse the output
        lines = result.stdout.strip().split('\n')
        if not lines:
            return []
            
        # Remove header if present (typically starts with "PID" or contains "pid")
        if lines and ('PID' in lines[0].upper() or 'pid' in lines[0].lower()):
            lines = lines[1:]
        
        # Parse each line to extract PID and command
        processes = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Split the line - first number is PID, rest is command
            # Handle case where PID might be right-aligned
            parts = line.split(None, 1)
            if len(parts) < 2:
                continue
                
            try:
                pid = int(parts[0])
                cmd = parts[1]
                
                # Apply regex filter
                if re.search(request.command_regex, cmd):
                    processes.append({
                        "processId": pid,
                        "processString": cmd
                    })
            except ValueError:
                # Skip lines where PID is not a valid integer
                continue
        
        return processes
        
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "message": "Process enumeration timed out"
            }
        )
    except re.error as e:
        raise HTTPException(
            status_code=400,
            detail={
                "code": 400,
                "message": f"Invalid regular expression: {str(e)}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "message": f"Internal server error: {str(e)}"
            }
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)