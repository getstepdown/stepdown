# Records docs/assets/demo.gif with charmbracelet/vhs (https://github.com/charmbracelet/vhs).
# Real commands, recorded cold and played back at 4x speed.
# Setup: export STEPDOWN_DEMO_DIR to a folder holding
#   banking77.jsonl       {"input": ..., "output": ...} rows from the Banking77 training split (CC-BY-4.0)
#   bge-small-en-v1.5/    the pinned encoder (see docs/reference.md#offline-embedding-model)
# then run: vhs benchmarks/demo.tape  (and move demo.gif to docs/assets/)

Output demo.gif
Set Shell "bash"
Set FontSize 15
Set Width 1100
Set Height 640
Set Padding 24
Set Theme "GitHub Dark"
Set TypingSpeed 180ms
Set PlaybackSpeed 4
Set Framerate 12
Set WindowBar Colorful

Hide
Type `cd "$STEPDOWN_DEMO_DIR" && python3.11 -m venv .venv-demo && export VIRTUAL_ENV_DISABLE_PROMPT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 && source .venv-demo/bin/activate && export PS1='$ ' && clear`
Enter
Sleep 8s
Show

Type 'pip install -q "stepdown[embed]"'
Enter
Wait@240s /^\$$/
Sleep 2s

Type "stepdown audit banking77.jsonl --embedding-model bge-small-en-v1.5 --encoding-cache \"
Enter
Type "    --teacher-cost-per-call 0.002 --monthly-calls 1000000 --out audit"
Enter
Wait@400s /^\$$/
Sleep 1s
Type "grep -A2 '^### Error budget' audit/report.md"
Enter
Sleep 6s

Type "stepdown compile --logs banking77.jsonl --name banking-intent --target-error 0.01 \"
Enter
Type "    --embedding-model bge-small-en-v1.5 --encoding-cache --out build"
Enter
Wait@240s /^\$$/
Sleep 1s
Type "stepdown report build/banking-intent | head -16"
Enter
Sleep 16s
