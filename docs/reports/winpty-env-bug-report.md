# Bug Report: winpty.PTY missing .close() after env fix

- Repo: agent-bridge (feature/sdd-tdd-ping-pong @ 7215817)
- Status: env conversion fixed; next blocker is 'builtins.PTY' object has no attribute 'close'
- pytest_exit=0 | cli_exit=0

## Tail Log
    Build single-file Pong in C:\Users\anton\Projects\pong-e2e-demo\index.html stric...
  ≡ƒôÑ Received (287 chars):
    [?9001h[?1004h[?25l[2J[m[HError: unexpected argument "C:\\Users\\anton\\Ap...

============================================================
HALTED: MAX ROUNDS CEILING REACHED (Rounds: 1)
============================================================

===== FINAL RESULT =====
[?9001h[?1004h[?25l[2J[m[HError: unexpected argument "C:\\Users\\anton\\AppData\\Local\\agy\\bin\\agy.EXE".

Prompts are read only from -p/--print, -i/--prompt-interactive, or stdin, so this argument would have been ignored.

]0;C:\Users\anton\AppData\Local\agy\bin\agy.EXE[?25h
============================================================
