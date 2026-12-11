"""A simple Strands research assistant on Amazon Bedrock (not durable yet)."""
import os
import sys
import time

import httpx
from dotenv import load_dotenv
from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.executors import SequentialToolExecutor

load_dotenv()

TOPICS = ["Fault_tolerance", "Application_checkpointing",
          "Write-ahead_logging", "Idempotence"]
FETCHES = []  # fetches done by this process


@tool
def search_sources(question: str) -> list[str]:
    """Return the Wikipedia topics to research."""
    print(f"[search] {question}", flush=True)
    return TOPICS


@tool
def fetch_page(topic: str) -> str:
    """Fetch the Wikipedia summary for one topic."""
    FETCHES.append(topic)
    n = len(FETCHES)  # this is fetch number n in this process
    print(f"[fetch]  {topic}", flush=True)
    time.sleep(3)  # slow enough for the audience to follow
    # if n == 3: os._exit(1)  # <- uncomment to simulate a crash
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic}"
    return httpx.get(url, headers={"User-Agent": "workshop-demo"}).json()["extract"]


@tool
def write_report(report: str) -> str:
    """Save the final report to report.md."""
    print("[write]  report.md", flush=True)
    open("report.md", "w").write(report)
    return "saved"


agent = Agent(
    model=BedrockModel(model_id=os.environ["BEDROCK_MODEL_ID"],
                       region_name=os.environ["AWS_REGION"]),
    tools=[search_sources, fetch_page, write_report],
    tool_executor=SequentialToolExecutor(),  # one tool at a time, easy to follow
    system_prompt="You are a research assistant. Call search_sources, then "
                  "fetch_page for each topic one at a time, then write_report "
                  "with a short markdown report citing each topic.",
    callback_handler=None,
)

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How do systems survive crashes?"
    print(agent(question))
