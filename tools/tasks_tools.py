from langchain.tools import tool
from .helpers import _format_issue


from jira import JIRA
from dotenv import load_dotenv
load_dotenv()
import os


jira = JIRA(
    server=os.environ['JIRA_SERVER_URL'],
    basic_auth=(
        os.environ['JIRA_EMAIL'],
        os.environ['JIRA_API_TOKEN']
    )
    )

print("List all Jira projects the user has access to.")
projects = jira.projects()
if not projects:
    print("No projects found.")
result="\n".join([f"🗂 {p.key} — {p.name}" for p in projects])
print(result)
# ─────────────────────────────────────────────
#  BUGS
# ─────────────────────────────────────────────
@tool
def create_issue(summary, description, issuetype, assignee: str = None, parent_key: str = None):
    """Create an issue in the default Jira project.
    Args:
        summary: Short issue title
        description: Issue description
        issuetype: Type of issue — must match one returned by get_issue_types, e.g. 'Bug', 'Story', 'Task'
        assignee: Email or account ID of the person to assign (optional)
        parent_key: Key of the parent Story/Epic to link this issue under (optional)
    """
    print("create_issue")
    project_key =os.environ['DEFAULT_JIRA_PROJECT']

    # Validate issuetype against what's actually allowed in this project
    project = jira.project(project_key)
    valid_types = {it.name.lower(): it.name for it in project.issueTypes}
    matched = valid_types.get(issuetype.strip().lower())
    if not matched:
        available = ", ".join(sorted(valid_types.values()))
        return f"❌ '{issuetype}' is not a valid issue type for project {project_key}. Available types: {available}"

    issue_dict = {
        "project": {"key": project_key},
        "summary": summary,
        "description": description,
        "issuetype": {"name": matched},  # use the exact-cased name Jira expects
    }
    print(issue_dict)

    assignee_note = ""
    if assignee:
        users = jira.search_users(query=assignee)
        if not users:
            return f"❌ No Jira user found matching '{assignee}'. Ticket not created — please confirm the name/email."
        if len(users) > 1:
            matches = ", ".join(f"{u.displayName} ({u.emailAddress})" for u in users[:5])
            return f"❌ Multiple users match '{assignee}': {matches}. Please specify which one."
        account_id = users[0].accountId
        issue_dict["assignee"] = {"accountId": account_id}
        assignee_note = f", assigned to {users[0].displayName}"

    if parent_key:
        issue_dict["parent"] = {"key": parent_key}

    new_issue = jira.create_issue(fields=issue_dict)
    result = f"Ticket created successfully: {new_issue.key}"
    if assignee:
        result += f", assigned to {assignee}"
    if parent_key:
        result += f", linked under {parent_key}"
    print(result)
    return result

@tool
def get_issue_types() -> str:
    """Get all available issue types in Jira.
   
    """
    project_key= os.environ['DEFAULT_JIRA_PROJECT']
    # Issue types scoped to a specific project (respects its issue type scheme)
    project = jira.project(project_key)
    issue_types = project.issueTypes
   

    if not issue_types:
        return "No issue types found."

    output = ["🏷 Available issue types:\n"]
    for it in issue_types:
        subtask_flag = " (subtask)" if getattr(it, 'subtask', False) else ""
        output.append(f"  - {it.name}{subtask_flag}: {getattr(it, 'description', '')}")
    return "\n".join(output)

@tool
def get_open_bugs() -> str:
    """Get all open bugs in a Jira project.
    """
    print("get_open_bugs")
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    jql = f'project = {project_key} AND issuetype = Bug AND statusCategory != Done ORDER BY created DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No open bugs found in project {project_key}."
    return f"🐛 Open bugs in {project_key} ({len(issues)}):\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def get_bugs_by_priority(priority: str = "High") -> str:
    """Get bugs filtered by priority in a project.
    Args:
        priority: Priority level — 'Highest', 'High', 'Medium', 'Low', 'Lowest'
    """
    print("get_bugs_by_priority")
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    jql = f'project = {project_key} AND issuetype = Bug AND priority = "{priority}" AND statusCategory != Done ORDER BY created DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No {priority} priority bugs found."
    return f"🔴 {priority} bugs in {project_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 

@tool
def get_bugs() -> str:
    """Get bugs in a project.
    """
    print("get_bugs")
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    jql = f'project = {project_key} AND issuetype = Bug  AND statusCategory != Done ORDER BY created DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No bugs found."
    return f"🔴  bugs in {project_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 


# ─────────────────────────────────────────────
#  COMMENTS
# ─────────────────────────────────────────────

@tool
def get_issue_comments(issue_key: str) -> str:
    """Get all comments on a Jira issue.
    Args:
        issue_key: Issue key like 'EFF-123'
    """
    print("get_issue_comments")
    comments = jira.comments(issue_key)
    if not comments:
        return f"No comments on {issue_key}."
    output = [f"💬 Comments on {issue_key} ({len(comments)} total):\n"]
    for c in comments:
        output.append(f"  [{c.created[:10]}] {c.author.displayName}:\n  {c.body[:300]}\n")
    return "\n".join(output)
 
 
@tool
def add_comment(issue_key: str, comment: str) -> str:
    """Add a comment to a Jira issue.
    Args:
        issue_key: Issue key like 'EFF-123'
        comment: The comment text to add
    """
    print("add_comment")
    jira.add_comment(issue_key, comment)
    return f"✅ Comment added to {issue_key}"



# ─────────────────────────────────────────────
#  ISSUES — SEARCH & RETRIEVE
# ─────────────────────────────────────────────

@tool
def get_issue(issue_key: str) -> str:
    """Get full details of a specific Jira issue by its key.
    Args:
        issue_key: Issue key like 'EFF-123'
    """
    issue = jira.issue(issue_key)
    f = issue.fields
    assignee = getattr(f.assignee, 'displayName', 'Unassigned') if f.assignee else 'Unassigned'
    reporter  = getattr(f.reporter,  'displayName', 'Unknown')  if f.reporter  else 'Unknown'
    comments  = jira.comments(issue)
    comment_text = ""
    if comments:
        latest = comments[-1]
        comment_text = f"\n   Last comment ({latest.author.displayName}): {latest.body[:200]}"
    return (
        f"🔖 {issue.key}: {f.summary}\n"
        f"   Type       : {f.issuetype.name}\n"
        f"   Status     : {f.status.name}\n"
        f"   Priority   : {getattr(f.priority, 'name', 'None')}\n"
        f"   Assignee   : {assignee}\n"
        f"   Reporter   : {reporter}\n"
        f"   Created    : {f.created[:10]}\n"
        f"   Updated    : {f.updated[:10]}\n"
        f"   Labels     : {', '.join(f.labels) or 'None'}\n"
        f"   Description: {(f.description or 'No description')[:400]}"
        f"{comment_text}"
    )
 
 
@tool
def search_issues(jql_query: str) -> str:
    """Search Jira issues using a JQL query string.
    Args:
        jql_query: A valid JQL query (e.g. 'project = EFF AND status = "In Progress"')
    """
    issues = jira.search_issues(jql_query)
    if not issues:
        return "No issues found for that query."
    return f"Found {len(issues)} issues:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def get_issues_by_status(status: str) -> str:
    """Get issues in a project filtered by status.
    Args:
        status: Status name like 'To Do', 'In Progress', 'Done', 'In Review'
    
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    jql = f'project = {project_key} AND status = "{status}" ORDER BY updated DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No issues with status '{status}' in {project_key}."
    return f"Issues with status '{status}' in {project_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def get_issues_by_type(issue_type: str) -> str:
    """Get issues filtered by type in a project.
    Args:
        issue_type: Type like 'Bug', 'Story', 'Task', 'Epic', 'Sub-task'
       
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    jql = f'project = {project_key} AND issuetype = "{issue_type}" AND statusCategory != Done ORDER BY created DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No '{issue_type}' issues found in {project_key}."
    return f"{issue_type}s in {project_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def search_issues_by_text(keyword: str) -> str:
    """Search issues whose summary or description contains a keyword.
    Args:
        keyword: Text to search for
  
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    project_filter = f'project = {project_key} AND ' if project_key else ''
    jql = f'{project_filter}text ~ "{keyword}" ORDER BY updated DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No issues found matching '{keyword}'."
    return f"Issues matching '{keyword}':\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
 

# ─────────────────────────────────────────────
#  PERSON / ASSIGNEE
# ─────────────────────────────────────────────

@tool
def get_issues_assigned_to(account_name: str) -> str:
    """Get all open issues assigned to a specific person.
    Args:
        account_name: Display name or email of the person (e.g. 'ahlem.ammar')

    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    project_filter = f'project = {project_key} AND ' if project_key else ''
    jql = f'{project_filter}assignee = "{account_name}" AND statusCategory != Done ORDER BY updated DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No open issues assigned to '{account_name}'."
    return f"Open issues for {account_name}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def get_my_issues( ) -> str:
    """Get all open issues assigned to the currently authenticated user.
     
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    project_filter = f'project = {project_key} AND ' if project_key else ''
    jql = f'{project_filter}assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return "No open issues assigned to you."
    return f"Your open issues:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 
@tool
def get_issues_reported_by(account_name: str) -> str:
    """Get all issues reported/created by a specific person.
    Args:
        account_name: Display name or email of the reporter
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    project_filter = f'project = {project_key} AND ' if project_key else ''
    jql = f'{project_filter}reporter = "{account_name}" ORDER BY created DESC'
    issues = jira.search_issues(jql)
    if not issues:
        return f"No issues reported by '{account_name}'."
    return f"Issues reported by {account_name}:\n\n" + "\n".join([_format_issue(i) for i in issues])


# ─────────────────────────────────────────────
#  PROJECTS
# ─────────────────────────────────────────────


@tool
def list_projects() -> str:
    """List all Jira projects In JIRA ."""
    print("List all Jira projects the user has access to.")
    projects = jira.projects()
    if not projects:
        return "No projects found."
    return "\n".join([f"🗂 {p.key} — {p.name}" for p in projects])
 
 
@tool
def get_project_info() -> str:
    """Get detailed information about a specific Jira project.

    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    p = jira.project(project_key)
    lead = getattr(p, 'lead', None)
    lead_name = lead.displayName if lead else 'N/A'
    return (
        f"Project : {p.name}\n"
        f"Key     : {p.key}\n"
        f"Lead    : {lead_name}\n"
        f"Type    : {getattr(p, 'projectTypeKey', 'N/A')}\n"
        f"URL     : https://effia.atlassian.net/jira/software/projects/{p.key}/boards"
    )
 
# ─────────────────────────────────────────────
#  SPRINTS & EPICS
# ─────────────────────────────────────────────

@tool
def get_sprint_issues(sprint_name: str = "active") -> str:
    """Get issues in the active sprint or a named sprint.
    Args:
        sprint_name: 'active' for current sprint, or exact sprint name
    """
    project_key=os.environ['DEFAULT_JIRA_PROJECT']
    if sprint_name == "active":
        jql = f'project = {project_key} AND sprint in openSprints() ORDER BY status ASC'
    else:
        jql = f'project = {project_key} AND sprint = "{sprint_name}" ORDER BY status ASC'
    issues = jira.search_issues(jql, maxResults=50)
    if not issues:
        return f"No issues found in sprint '{sprint_name}' for {project_key}."
    return f"Sprint issues in {project_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
  
@tool
def get_epic_issues(epic_key: str) -> str:
    """Get all issues linked to a specific Epic.
    Args:
        epic_key: The epic issue key (e.g. 'EFF-10')
    """
    jql = f'"Epic Link" = {epic_key} OR parent = {epic_key} ORDER BY status ASC'
    issues = jira.search_issues(jql, maxResults=50)
    if not issues:
        return f"No issues found under epic {epic_key}."
    return f"Issues under epic {epic_key}:\n\n" + "\n".join([_format_issue(i) for i in issues])
 
 