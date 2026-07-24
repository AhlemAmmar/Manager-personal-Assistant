from langchain.tools import tool, ToolRuntime

from agents.calendar_agent import calendar_agent
from agents.email_agent import email_agent
from agents.tasks_agent import jira_agent


@tool
def schedule_event(request: str, runtime: ToolRuntime) -> str:
    """Schedule calendar events using natural language.

    Use this when the user wants to create, modify, or check calendar appointments.
    Handles date/time parsing, availability checking, and event creation.

    Input: Natural language scheduling request (e.g., 'meeting with design team
    next Tuesday at 2pm')
    """
    print("event schedule calling ...")
    original_user_message = next(
        message for message in runtime.state["messages"]
        if message.type == "human"
    )
    prompt = (
        "You are assisting with the following user inquiry:\n\n"
        f"{original_user_message.text}\n\n"
        "You are tasked with the following sub-request:\n\n"
        f"{request}"
    )
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": prompt}],
    })
    return result["messages"][-1].text


@tool
def manage_email(request: str, runtime: ToolRuntime) -> str:
    """Send emails using natural language."""
    print("Calling the Email manager Agent")
    original_user_message = next(
        message for message in runtime.state["messages"]
        if message.type == "human"
    )
    prompt = (
        "You are assisting with the following user inquiry:\n\n"
        f"{original_user_message.text}\n\n"
        "You are tasked with the following sub-request:\n\n"
        f"{request}"
    )
    config = {"configurable": {"thread_id": runtime.config["configurable"]["thread_id"]}}
    result = email_agent.invoke({
        "messages": [{"role": "user", "content": prompt}]
    },
    config=config,)
    return result["messages"][-1].text

@tool
def manage_tasks(request : str,runtime:ToolRuntime):
    """manage jira tasks"""
    original_user_message = next(
        message for message in runtime.state["messages"]
        if message.type == "human"
    )
    prompt = (
        "You are assisting with the following user inquiry:\n\n"
        f"{original_user_message.text}\n\n"
        "You are tasked with the following sub-request:\n\n"
        f"{request}"
    )
    config = {"configurable": {"thread_id": runtime.config["configurable"]["thread_id"]}}

    result = jira_agent.invoke({
        "messages": [{"role": "user", "content": prompt}],
          
    } ,  config=config,)
    return result["messages"][-1].text
