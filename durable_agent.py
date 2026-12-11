"""The same Strands agent, made durable on Diagrid: every model and tool call is a recorded step."""
from diagrid.agent.core.state import DaprStateStore
from diagrid.agent.strands import DaprWorkflowAgentRunner

from agent import agent

runner = DaprWorkflowAgentRunner(agent, name="research-agent",
                                 state_store=DaprStateStore("kvstore"))  # project's managed store
runner.serve(port=5001)  # POST /agent/run  {"task": "..."}
