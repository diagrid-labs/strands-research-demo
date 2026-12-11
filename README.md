# Durable Strands research agent with Diagrid

> **New to Diagrid?** Start with the **[Diagrid quickstarts](https://docs.diagrid.io/getting-started/quickstarts/)**
> for durable AI agents, workflows and apps
> ([code on GitHub](https://github.com/diagridio/catalyst-quickstarts)).
>
> **Not using Claude Code?** The same prompts work in other coding tools such as
> **GitHub Copilot** and **Codex**. Install the Diagrid skills and connect the Diagrid MCP
> server for your tool by following the
> [Diagrid plugin install steps](https://github.com/diagridio/catalyst-ai#install).

A [Strands Agents](https://strandsagents.com) research assistant on Amazon Bedrock that
**survives crashes**. Kill it partway through a task and restart it: it picks up at the
step that crashed instead of starting over. The finished steps (model calls and tool
calls) were recorded in [Diagrid](https://www.diagrid.io), so they are not run or paid for again.

You build it from an empty folder with a few prompts in Claude Code, in about 30 minutes.
A web version of this guide is in [`docs/index.html`](docs/index.html).

```
 your laptop                     Diagrid                         AWS
┌──────────────────┐  records   ┌─────────────────────────┐    ┌──────────────┐
│ Strands agent    │──────────▶│ workflow run history     │    │ Bedrock      │
│ (durable_agent)  │◀──────────│ resume after a crash     │    │ Claude model │
└──────────────────┘  resumes   └─────────────────────────┘    └──────────────┘
         └─────────────────────── model calls ───────────────────────▲
```

---

## 1. What you need

- [ ] A **Diagrid account**: sign up at [catalyst.diagrid.io](https://catalyst.diagrid.io)
- [ ] **Claude Code**: [claude.com/claude-code](https://claude.com/claude-code), or
      GitHub Copilot or Codex ([setup for those](https://github.com/diagridio/catalyst-ai#install))
- [ ] **Python 3.12 or 3.13** and **[uv](https://docs.astral.sh/uv/)**
- [ ] **AWS** with access to Claude on **Amazon Bedrock** (this guide uses `eu-west-1`).
      Any model Strands supports works; Bedrock is what the prompts use.

## 2. Set up (5 minutes)

1. **Sign in to AWS** (opens a browser):
   ```bash
   aws login
   ```
2. **Install the Diagrid plugin for Claude Code:**
   ```bash
   claude plugin marketplace add diagridio/catalyst-ai
   claude plugin install diagrid@diagrid
   ```
3. **Sign in to Diagrid from Claude Code.** Start `claude` in an empty folder, type `/mcp`,
   pick `plugin:diagrid:diagrid` and choose **Authenticate**. In the browser, pick your
   organization and **approve write access**.

## 3. The prompts

Run these in Claude Code, in order, in an empty folder. Each one says what you should see.
In GitHub Copilot or Codex, paste the same prompts. Where a prompt starts with
`/diagrid:diagrid-agent-durability`, ask your tool to use the `diagrid-agent-durability`
skill instead.

### Prompt 1: check you're connected

```text
Check that I'm connected to Diagrid (which organization and project?) and that I can call
Claude on Amazon Bedrock in eu-west-1 with model eu.anthropic.claude-sonnet-5-5.
```

**You should see:** your Diagrid organization and the project `default`, and a short reply
from the Bedrock model. If the model ID isn't available in your account, ask Claude to list
the Claude inference profiles in your region and pick one.

### Prompt 2: build a plain Strands agent

```text
Create a simple Strands Agents research assistant in Python with uv, in a new folder
strands-research-demo.
- Use Amazon Bedrock. Put AWS_REGION=eu-west-1 and
  BEDROCK_MODEL_ID=eu.anthropic.claude-sonnet-5-5 in .env (gitignored), load it with
  python-dotenv, and pass region_name to BedrockModel explicitly.
- Add "botocore[crt]" as a dependency (needed for credentials from `aws login`).
- Three tools:
  - search_sources(question) returns 4 fixed Wikipedia topics: Fault_tolerance,
    Application_checkpointing, Write-ahead_logging, Idempotence.
  - fetch_page(topic) gets the topic's summary from
    https://en.wikipedia.org/api/rest_v1/page/summary/<topic>, sleeps 3 seconds and prints
    "[fetch] <topic>".
  - write_report(report) saves report.md and prints "[write] report.md".
- Run tools one at a time with SequentialToolExecutor.
- In fetch_page, keep a module-level list of fetches, record this fetch's number n when it
  starts, and add this line after the sleep, commented out:
  # if n == 3: os._exit(1)  # <- uncomment to simulate a crash
- Take the question from the command line, default "How do systems survive crashes?".
Keep it short, then run it once.
```

**You should see:** `[search]`, then four `[fetch]` lines about 3 seconds apart, then
`[write] report.md` and a short answer.

### Prompt 3: show the problem

```text
Uncomment the crash line in fetch_page and run the agent twice. Show me where each run
stopped. Then comment the line out again.
```

**You should see:** both runs die after the third fetch, and the second run starts over
from `[search]`. A plain agent keeps nothing, so every crash means starting over and
paying for every model call again.

### Prompt 4: make it durable

```text
/diagrid:diagrid-agent-durability Make the Strands agent in this folder durable on
Diagrid, in my default project. Keep the Bedrock model and the tools unchanged, keep the
change as small as possible, and use the project's managed kvstore for the agent's history.
```

**You should see:** Claude adds the Diagrid adapter (`diagrid[strands]`), creates an
`Agent` resource named something like `research-agent` in Diagrid, writes its connection
into `.env`, and adds a small `durable_agent.py`. Your agent code doesn't change:

```python
from diagrid.agent.core.state import DaprStateStore
from diagrid.agent.strands import DaprWorkflowAgentRunner
from agent import agent

runner = DaprWorkflowAgentRunner(agent, name="research-agent",
                                 state_store=DaprStateStore("kvstore"))
runner.serve(port=5001)  # POST /agent/run  {"task": "..."}
```

### Prompt 5: crash it and watch it resume

```text
Uncomment the crash line. Start the durable agent and send it a research question. When
it crashes, restart it without changing any code, and show me that the same run resumed
and finished. Then comment the crash line out and stop the agent.
```

**You should see:** the first process dies after the third fetch. After the restart there
is no `[search]` and no first two fetches. It continues at the step that crashed:

```
[fetch]  Write-ahead_logging
[fetch]  Idempotence
[write]  report.md
```

### Prompt 6: see the proof

```text
Show me the last workflow run for research-agent in my default project: which steps ran
before the crash and which after. Give me the Diagrid console link.
```

**You should see:** one run ID, its recorded steps (`strands_call_model`,
`strands_execute_tool`, …) and a link to the run in the Diagrid console.

## 4. Learn the Diagrid CLI (optional, 10 minutes)

Claude Code used Diagrid for you. The `diagrid` command line shows you the same things
directly, from your own terminal. There is also a
[web version of this section](https://diagrid-labs.github.io/strands-research-demo/cli.html).

**Install it and sign in**

```bash
curl -o- https://downloads.diagrid.io/cli/install.sh | bash
diagrid login                 # opens your browser
diagrid whoami                # shows your organization
diagrid project use default   # so you don't need --project on every command
```

**Give the agent an identity and get its connection values**

Every app or agent that talks to Diagrid needs its own **identity**. Creating one gives
you an **API token**. The agent sends that token, with your project's endpoints, every time
it connects, so Diagrid knows which agent is calling and what it is allowed to do. Prompt 4
did this for you. This is how to do it yourself:

```bash
diagrid agent create research-agent --project default --wait

cat >> .env <<EOF
APP_ID=research-agent
DAPR_API_TOKEN=$(diagrid agent get research-agent --project default -o json | jq -r '.status.appIds[0].status.apiToken')
DAPR_GRPC_ENDPOINT=$(diagrid project get default -o json | jq -r '.status.endpoints.grpc.url')
DAPR_HTTP_ENDPOINT=$(diagrid project get default -o json | jq -r '.status.endpoints.http.url')
EOF
```

The first line creates the identity `research-agent`. The rest writes four lines to `.env`:
the identity name, its token, and the project's gRPC and HTTP addresses. `durable_agent.py`
reads them when it starts (the VS Code tasks run it with `--env-file .env`). It needs
[jq](https://jqlang.org). If `.env` already has these lines, delete them first. Keep `.env`
out of git: the token is a password for the agent.

**Look around**

| Command | What it shows |
| --- | --- |
| `diagrid project list` | Your projects. `default` is the one the agent uses |
| `diagrid agent list` | The `research-agent` you created in prompt 4 |
| `diagrid kv list` | `kvstore`, where the agent keeps its conversation memory |
| `diagrid workflow list` | Every run of the agent, newest first, with its status |

**Watch a crash from the CLI.** During prompt 5, after the agent crashes and before you
restart it, run:

```bash
diagrid workflow list --status running
```

The run is still there, waiting, even though the agent process is gone. Restart the agent
and run `diagrid workflow list` again: the same run ID is now `completed`.

**Look inside one run.** Copy a workflow ID from the list:

```bash
diagrid workflow get <workflow-id> --id research-agent
```

It prints the question, the answer and every recorded step. To count the steps:

```bash
diagrid workflow get <workflow-id> --id research-agent | grep "name: strands" | sort | uniq -c
```

```
   8     name: strands_call_model      ← model calls
  12     name: strands_execute_tool    ← tool calls
   2     name: strands_load_history    ← memory read
   2     name: strands_save_history    ← memory write
```

**Bonus: give an MCP server an identity and pick its tools.** This registers the public
[DeepWiki](https://deepwiki.com) MCP server, which answers questions about GitHub repos,
and lets `research-agent` use only two of its three tools:

```bash
diagrid mcpserver create deepwiki --url https://mcp.deepwiki.com/mcp --scope research-agent
diagrid mcpserver access grant deepwiki --caller research-agent \
  --allow-tools read_wiki_structure,read_wiki_contents
diagrid mcpserver access test deepwiki --caller research-agent --tool read_wiki_structure   # ALLOWED
diagrid mcpserver access test deepwiki --caller research-agent --tool ask_wiki_question     # DENIED
```

Then run `uv run --env-file .env mcp_agent.py` (or the VS Code task **5 Run MCP agent**).
The agent tries `ask_wiki_question` first, gets **403 Forbidden** from Diagrid, and falls
back to the two tools it is allowed to use.

Type `diagrid --help` or `diagrid <command> --help` to see everything else.

## 5. Use it on your own agent

Open your own agent's folder in Claude Code and run:

```text
/diagrid:diagrid-agent-durability Make the <framework> agent in this folder durable on
Diagrid, in my default project. Keep the model and tools unchanged.
```

Adapters exist for Strands, LangGraph, CrewAI, Google ADK, OpenAI Agents, Pydantic AI,
LangChain, smolagents, Claude Agent SDK and more in Python, plus .NET, Java, Go and
TypeScript (Mastra). An agent with its own hand-written loop works too.

## 6. Where to go next

- **[Diagrid quickstarts](https://docs.diagrid.io/getting-started/quickstarts/)**: step-by-step
  guides for durable AI agents, workflows and apps. The code is in
  [diagridio/catalyst-quickstarts](https://github.com/diagridio/catalyst-quickstarts).
- **[Diagrid docs](https://docs.diagrid.io)** and the **[Diagrid console](https://catalyst.diagrid.io)**.
- More Claude Code commands from the Diagrid plugin:

| Command in Claude Code | What it does |
| --- | --- |
| `/diagrid:diagrid-deploy` | Sets up an app, agent or MCP server in Diagrid with its connections, and checks each came up |
| `/diagrid:diagrid-workflow-scaffold` | Creates a durable Dapr Workflow from a description |
| `/diagrid:diagrid-workflow-from-diagram` | Turns a diagram (Mermaid, BPMN, a whiteboard photo) into a workflow |
| `/diagrid:diagrid-activity-idempotency` | Makes tools with side effects (payments, email) safe to retry |
| `/diagrid:diagrid-debug` | Finds out why a run is stuck or failed, and reruns or stops it |
| `/diagrid:diagrid-migrate-temporal` | Moves Temporal workflows onto Diagrid |

## 7. If you get stuck

| What you see | Fix |
| --- | --- |
| `Your session has expired` or `ExpiredToken` | Run `aws login` again |
| `MissingDependencyException ... botocore[crt]` | `uv add "botocore[crt]"` |
| `The provided model identifier is invalid` | Pass `region_name` to `BedrockModel`; the AWS profile's default region may not have the model |
| Pages come back as scripts and no text | Use the Wikipedia summary API, not the HTML page |
| `NOT_AUTHENTICATED`, or the wrong Diagrid organization | `/mcp` → `plugin:diagrid:diagrid` → Clear authentication → Authenticate, and pick the right organization |
| `address already in use` on port 5001 | An agent is already running: `kill $(lsof -ti :5001)` |
| Ctrl-C lets the run finish instead of crashing | Expected: it shuts down politely. Use the crash line |
| The plain agent prints all four fetches, then crashes | Its tools are running in parallel: add `SequentialToolExecutor` |

---

## Run this repo instead of building it

```bash
git clone https://github.com/diagrid-labs/strands-research-demo
cd strands-research-demo
cp .env.example .env        # set your AWS region and Bedrock model
uv sync
uv run agent.py             # the plain agent
```

To make it durable, open the folder in Claude Code and ask:

```text
/diagrid:diagrid-agent-durability This Strands agent already has durable_agent.py. Create
its Agent resource named research-agent in my default project and write its connection
into .env.
```

Then start it with `uv run --env-file .env durable_agent.py` and send a question:

```bash
curl -X POST localhost:5001/agent/run -H 'Content-Type: application/json' \
  -d '{"task":"How do systems survive crashes?"}'
```

The repo also has VS Code tasks (**Terminal → Run Task…**) and `demo.http` for presenting,
and [`WORKSHOP_STEPS.md`](WORKSHOP_STEPS.md) has the presenter's script.

| File | What it is |
| --- | --- |
| `agent.py` | The plain Strands agent, with the crash line |
| `durable_agent.py` | The whole durability change |
| `.env.example` | Settings to copy into `.env` |
| `demo.http` | Send a question from VS Code (REST Client extension) |
| `.vscode/tasks.json` | One task per demo step |
| `WORKSHOP_STEPS.md` | The presenter's script |
| `docs/index.html` | This guide as a web page |
