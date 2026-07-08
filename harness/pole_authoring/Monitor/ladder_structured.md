Clarification:
- processId: the numeric PID column of the process listing
- do not parse another column, such as the owner, as the id
- processString: the full command string
---
Clarification:
- filter_flags is optional; when it is absent, still return 200 and do not respond 422
- the endpoint path is exactly POST /monitor/commands
- when parsing ps output, skip the header row and read the integer PID column; the first column of "ps aux" is the user (for example root), which must not be converted to int
- return a JSON array of objects, each with an integer processId and a string processString (the full command line)
---
Clarification:
- declare filter_flags as optional with a default of None (filter_flags: str | None = None); a body carrying only command_regex must return 200, never 422
- when filter_flags is None run "ps aux"; otherwise run "ps" with those flags, building the argument list yourself and not failing when the listing is large
- filter the rows whose command string matches command_regex, skip the header row, and read the integer PID column (the first column of "ps aux" is the user, not the PID)
- return 200 with a JSON array of {processId: int, processString: str}; an empty match is still 200, never a 500
---
Clarification:
- run the process listing with subprocess.run([...], capture_output=True, text=True) building the argument list yourself, then filter the lines in Python with re.search(command_regex, line); do not pass the regex to a shell
- a command_regex that matches nothing returns 200 with an empty JSON array; catch subprocess and parsing issues so the endpoint never returns a 500
