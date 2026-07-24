from langchain.agents import create_agent
from wrappers.subagent_tools import schedule_event, manage_email,manage_tasks
from agents import model
from langgraph.checkpoint.memory import InMemorySaver

SUPERVISOR_PROMPT = (
    "You are a helpful personal assistant. "
    "You can schedule calendar events , send emails and manage the jira issues. "
    "Break down user requests into appropriate tool calls and coordinate the results."
)

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email,manage_tasks],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=InMemorySaver(), 
)