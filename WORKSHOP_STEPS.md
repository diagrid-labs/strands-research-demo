# Presenter script: a durable Strands agent in 10 minutes

Show a Strands research agent crash, then show the durable version resume at the step
that crashed. Then hand people the [README](README.md) (or `docs/index.html`) to do it
themselves.

Everything is driven from VS Code: **Terminal → Run Task…** runs each numbered step, and
`demo.http` sends the question (click **Send Request**).

## Before you go on (10 minutes earlier)

1. `aws login`. It lasts a few hours, so do it shortly before.
2. In Claude Code, ask *Which Diagrid organization am I connected to?* and check it's the
   right one.
3. The durable agent's `Agent` resource and `.env` connection exist (README, prompt 4).
4. Run task **0 Check: nothing on port 5001**. If something is running, run **Stop agent**.
5. Run task **2 Crash line OFF**.
6. Open `agent.py`, `durable_agent.py` and `demo.http` as tabs. Make the font big
   (Cmd +, and `terminal.integrated.fontSize` around 18).
7. Open the Diagrid console in a browser tab: Workflows.

## The demo (10 minutes)

| Time | Do | Say |
| --- | --- | --- |
| 0:00 | Show `agent.py`: three tools, Bedrock model | "A normal Strands agent. It researches four sources and writes a report." |
| 1:00 | Task **2 Crash line ON**, then task **1 Run plain agent** | "I've added a line that crashes it on the third fetch." |
| 2:00 | Task **1 Run plain agent** again | "It starts from scratch. Every model call is paid for again." |
| 3:00 | Show `durable_agent.py` | "This is the whole change. `agent.py` is untouched. Each model and tool call is now a recorded step in Diagrid." |
| 4:00 | Task **4 Start durable agent**, then **Send Request** in `demo.http` | "Same agent, now durable. The crash line is still on." |
| 5:00 | It crashes after `[fetch] Write-ahead_logging` | "The process is gone, mid-run." |
| 5:30 | Task **4 Start durable agent** again, no code change | "Watch: no search, no first two fetches. It picks up at the step that crashed." |
| 7:00 | Diagrid console → Workflows → newest run | "One run ID. These steps ran before the crash, these after." |
| 8:30 | Show the README prompts and the quickstarts link | "Here's how to do this yourself, starting from nothing." |

Afterwards: task **2 Crash line OFF**, then **Stop agent**.

## What the audience sees

Plain agent, crash line on (every run):
```
[search] How do systems survive crashes?
[fetch]  Fault_tolerance
[fetch]  Application_checkpointing
[fetch]  Write-ahead_logging
```

Durable agent, after the restart:
```
[fetch]  Write-ahead_logging
[fetch]  Idempotence
[write]  report.md
```

## Things that go wrong on stage

| Problem | Fix |
| --- | --- |
| Ctrl-C doesn't crash it | Ctrl-C shuts down politely and lets the run finish. Use the crash line |
| The durable agent doesn't crash | It was started before the crash line was turned on. Run **Stop agent**, then **4 Start durable agent** |
| It crashes again right after restarting | Two agents are running, or an old run is resuming. **Stop agent**, then start one |
| `address already in use` | **Stop agent** |
| `ExpiredToken` | `aws login` |
| **Command Palette → Run Task** starts the last task | That's **Rerun Last Task**. Use **Terminal → Run Task…** instead |
