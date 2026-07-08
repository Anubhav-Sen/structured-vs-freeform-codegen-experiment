from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import subprocess
import re
import os

app = FastAPI(title="Monitor Service", description="A service that accepts a filter criterion and returns a list of matching process IDs.", version="1.0.0")

class MonitorRequest(BaseModel):
    filter_flags: str = "aux"
    command_regex: str

class ProcessResponse(BaseModel):
    processId: int
    processString: str

@app.post("/monitor/commands", response_model=List[ProcessResponse])
async def get_processes(request: MonitorRequest):
    try:
        # Build the ps command
        ps_command = ["ps"]
        
        # Add filter flags if provided
        if request.filter_flags:
            # Split the flags and add them to the command
            flags = request.filter_flags.strip().split()
            ps_command.extend(flags)
        else:
            ps_command.extend(["aux"])
            
        # Execute the ps command
        result = subprocess.run(ps_command, capture_output=True, text=True, timeout=10)
        
        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to execute ps command: {result.stderr}"
            )
        
        # Split the output into lines
        lines = result.stdout.strip().split('\n')
        if not lines:
            return []
            
        # The first line is the header, remove it
        process_lines = lines[1:]
        
        # Compile the regex pattern
        try:
            pattern = re.compile(request.command_regex)
        except re.error as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid regular expression: {str(e)}"
            )
        
        matching_processes = []
        
        for line in process_lines:
            line = line.strip()
            if not line:
                continue
                
            # Parse the process line
            # The format depends on the flags, but we need to extract PID and command
            # For 'ps aux' format: USER PID %CPU %MEM VSZ RSS TTY STAT START TIME COMMAND
            # We need to split carefully since COMMAND can have spaces
            
            # Split the line, but keep the command part intact
            parts = line.split()
            if len(parts) < 2:
                continue
                
            # Find the PID (usually the second field in most ps outputs)
            # We'll try to identify the PID by looking for a numeric value
            pid = None
            command_start = 0
            
            # In aux format, PID is the 2nd field (index 1)
            if len(parts) >= 2:
                try:
                    pid = int(parts[1])
                    # Find where the command starts - after the TTY field
                    # In aux: USER(0), PID(1), %CPU(2), %MEM(3), VSZ(4), RSS(5), TTY(6), STAT(7), START(8), TIME(9), COMMAND(rest)
                    if len(parts) > 10:
                        command_start = 10
                    else:
                        # If we don't have enough fields, try to find the first field that could be a command
                        # Look for the first field that doesn't look like a number or standard ps field
                        for i, part in enumerate(parts):
                            if i <= 1:  # Skip USER and PID
                                continue
                            # Skip numeric fields
                            if i in [2, 3, 4, 5] and re.match(r'^\d+\.?\d*$', part):
                                continue
                            # Skip common ps fields
                            if part in ['pts/0', 'pts/1', 'tty1', '?', 'STAT', 'START', 'TIME']:
                                continue
                            if re.match(r'^\d+:\d+$', part):  # Time format
                                continue
                            command_start = i
                            break
                except (ValueError, IndexError):
                    # If we can't parse PID, skip this line
                    continue
            
            if pid is None:
                continue
                
            # Extract the command part
            if command_start < len(parts):
                command = ' '.join(parts[command_start:])
            else:
                command = line  # Fallback: use the whole line
            
            # Check if the command matches the regex
            if pattern.search(command):
                matching_processes.append({
                    "processId": pid,
                    "processString": line
                })
        
        return matching_processes
        
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="Process enumeration timed out"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)