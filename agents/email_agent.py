
## Create an email agent

from langchain.agents import create_agent
from agents import model
from tools.email_tools import send_email,read_emails,search_emails_by_recipient, search_emails_by_content
from middleware.approvals import email_approval
from langgraph.checkpoint.memory import InMemorySaver

EMAIL_AGENT_PROMPT = (
    "You are an email assistant. "
    "Compose professional emails based on natural language requests. "
    "Extract recipient information and craft appropriate subject lines and body text. "
    "Use send_email to send the message. "
    "Always confirm what was sent in your final response."
)

email_agent = create_agent(
    model,
    tools=[send_email,read_emails,search_emails_by_recipient, search_emails_by_content],
    system_prompt=EMAIL_AGENT_PROMPT,
    middleware=[email_approval],
     checkpointer=InMemorySaver(),
)
