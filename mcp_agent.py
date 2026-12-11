"""The research agent, now researching GitHub repos through the DeepWiki MCP server.

Every call goes through Diagrid as the research-agent identity, so Diagrid decides
which DeepWiki tools this agent may use. It is allowed two of the three.
"""
import json
import os
import sys

import httpx
from dotenv import load_dotenv
from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.executors import SequentialToolExecutor

load_dotenv()

# DeepWiki, reached through Diagrid (not directly), with this agent's identity.
DEEPWIKI = os.environ["DAPR_HTTP_ENDPOINT"].rstrip("/") + "/v1.0/diagrid/mcp/deepwiki"
HEADERS = {
    "dapr-api-token": os.environ["DAPR_API_TOKEN"],
    "Accept": "application/json, text/event-stream",
    "MCP-Protocol-Version": "2025-06-18",
}


def call_deepwiki(tool_name: str, arguments: dict) -> str:
    """Call one DeepWiki MCP tool through Diagrid, and return its text or Diagrid's refusal."""
    with httpx.Client(headers=HEADERS, timeout=120) as http:
        start = http.post(DEEPWIKI, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcp-agent", "version": "1"}}})
        if start.status_code != 200:
            return f"Refused by Diagrid: HTTP {start.status_code}"
        if session := start.headers.get("mcp-session-id"):
            http.headers["mcp-session-id"] = session
        http.post(DEEPWIKI, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        reply = http.post(DEEPWIKI, json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                         "params": {"name": tool_name, "arguments": arguments}})
        if reply.status_code != 200:
            print(f"[diagrid] {tool_name} refused: HTTP {reply.status_code}", flush=True)
            return f"Refused by Diagrid: HTTP {reply.status_code}, this agent may not call {tool_name}"
        body = reply.text
        if body.lstrip().startswith("event:") or body.lstrip().startswith("data:"):  # streamed reply
            body = [line[5:] for line in body.splitlines() if line.startswith("data:")][-1]
        message = json.loads(body)
        if "error" in message:  # DeepWiki itself reported a problem
            print(f"[deepwiki] {tool_name} error: {message['error'].get('message')}", flush=True)
            return f"DeepWiki error: {message['error'].get('message')}"
        return "\n".join(part.get("text", "") for part in message["result"]["content"])


@tool
def list_repo_topics(repo: str) -> str:
    """List the documentation topics for a public GitHub repo, such as dapr/dapr."""
    print(f"[deepwiki] topics   {repo}", flush=True)
    return call_deepwiki("read_wiki_structure", {"repoName": repo})


@tool
def read_repo_docs(repo: str, topic: str) -> str:
    """Read a public GitHub repo's documentation, starting at a topic from list_repo_topics."""
    print(f"[deepwiki] docs     {repo}: {topic}", flush=True)
    docs = call_deepwiki("read_wiki_contents", {"repoName": repo})  # every page, often 500k+ characters
    title = topic.lstrip("0123456789. ").lower()  # "7.1 Workflow Backend" -> "workflow backend"
    for page in docs.split("# Page: ")[1:]:
        if page.lower().startswith(title):
            return page[:20000]
    return f"No page titled {topic!r}. Pick a title from list_repo_topics."


@tool
def ask_repo(repo: str, question: str) -> str:
    """Ask DeepWiki's AI a question about a public GitHub repo."""
    print(f"[deepwiki] ask      {repo}: {question}", flush=True)
    return call_deepwiki("ask_wiki_question", {"repoName": repo, "question": question})


agent = Agent(
    model=BedrockModel(model_id=os.environ["BEDROCK_MODEL_ID"], region_name=os.environ["AWS_REGION"]),
    tools=[list_repo_topics, read_repo_docs, ask_repo],
    tool_executor=SequentialToolExecutor(),
    system_prompt="You are a research assistant for GitHub projects. First try ask_repo. "
                  "If it is refused, say so in one line, then use list_repo_topics and read_repo_docs on the most relevant topic. "
                  "Finish with a short answer that names the repo.",
    callback_handler=None,
)

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How does Dapr Workflow recover after a crash? Use the dapr/dapr repo."
    print(agent(question))
