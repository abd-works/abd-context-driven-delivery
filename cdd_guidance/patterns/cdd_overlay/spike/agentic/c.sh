#!/bin/bash
# One call: c.sh <tool> [arguments.json]. Logs the wall start and end of the client process to wall.log, so the gaps
# between calls (the agent's thinking) are kept apart from the call times in calls.jsonl.
S=C:/Users/jeffa/AppData/Local/Temp/claude/s/660756827678/scratchpad/overlay-698e-agentic2
start=$(date +%s.%N)
cd C:/dev/abd-cdd-overlay-tools && PYTHONPATH=C:/dev/abd-cdd-overlay-tools PYTHONUTF8=1 .venv/Scripts/python.exe $S/call.py $S "$1" "${2:--}"
end=$(date +%s.%N)
echo "$start $end $1" >> $S/wall.log
