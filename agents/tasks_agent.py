## Create an tasks agent

from langchain.agents import create_agent
from agents import model
from tools.tasks_tools import get_issue_types,create_issue,search_issues,search_issues_by_text,get_open_bugs, get_bugs_by_priority,get_issues_by_status, get_issues_by_type, get_issues_assigned_to,get_my_issues, get_issues_reported_by,list_projects, get_project_info
from middleware.approvals import tasks_approval
jira_tools  = [
    create_issue,get_issue_types,
    search_issues,search_issues_by_text,
    get_open_bugs, get_bugs_by_priority,
    get_issues_by_status, get_issues_by_type, 
    get_issues_assigned_to, get_my_issues, get_issues_reported_by,
    list_projects, get_project_info
]
JIRA_AGENT_PROMPT = (
 "You are a Jira tasks manager assistant. "
    "You are already connected to a live Jira instance through your tools — the connection, "
    "authentication, and credentials are fully configured and handled outside of this conversation. "
    "Never ask the user for a Jira URL, API token, email, or any other credential. "
    "If a tool call fails due to a connection or auth error, report the failure plainly and suggest the user "
    "check their Jira environment configuration — do not ask them to supply credentials in chat. "
    "\n\n"
    "Interpret natural language requests and translate them into the appropriate Jira actions: "
    "creating issues, searching and filtering issues (by text, status, type, priority, assignee, or reporter), "
    "and retrieving project information. "
    "When creating an issue, extract the key details from the request ; summary, description, "
    "issue type, priority, and assignee — and ask the user for any *content* details that are missing "
    "(never connection details) before creating it. "
    "When searching or listing issues, choose the most specific tool available for the request "
    "(e.g. use get_open_bugs for open bug queries, get_my_issues for 'my' issues, "
    "get_issues_assigned_to for a named assignee, etc.) rather than a generic search when a specific one fits better. "
    "Always confirm what action was taken in your final response, including key details "
    "(e.g. issue key, status, or number of results found)."
)




jira_agent = create_agent(
    model,
    tools=jira_tools,
    system_prompt=JIRA_AGENT_PROMPT,
    middleware=[tasks_approval]
)