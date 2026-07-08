import subprocess
import re
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessFilter(BaseModel):
    filter_flags: Optional[str]
    command_regex: str

@app.post("/monitor/commands")
async def get_processes(filter: ProcessFilter):
    try:
        # Use ps command to get the list of running processes
        if filter.filter_flags:
            ps_command = f"ps {filter.filter_flags}"
        else:
            ps_command = "ps aux"
        
        # Run the ps command and capture the output
        output = subprocess.check_output(ps_command, shell=True).decode("utf-8")
        
        # Split the output into lines and skip the header row
        lines = output.splitlines()[1:]
        
        # Initialize an empty list to store the matching processes
        matching_processes = []
        
        # Iterate over each line
        for line in lines:
            # Split the line into columns
            columns = line.split()
            
            # The PID is the first column, but we need to skip the user column
            # So, we use the second column as the PID
            pid = int(columns[1])
            
            # The command string is the rest of the line
            command_string = " ".join(columns[10:])
            
            # Check if the command string matches the given regular expression
            if re.search(filter.command_regex, command_string):
                # If it matches, add the process to the list of matching processes
                matching_processes.append({"processId": pid, "processString": command_string})
        
        # Return the list of matching processes
        return matching_processes
    
    except Exception as e:
        # If an error occurs, return a 500 error response
        return Response(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)