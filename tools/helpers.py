import os


def _format_issue(issue) -> str:
    """Helper: format a single Jira issue into readable text."""
    f = issue.fields
    assignee = getattr(f.assignee, 'displayName', 'Unassigned') if f.assignee else 'Unassigned'
    reporter  = getattr(f.reporter,  'displayName', 'Unknown')  if f.reporter  else 'Unknown'
    return (
        f"🔖 [{issue.key}] {f.summary}\n"
        f"   Link      : <{os.environ.get('JIRA_SERVER_URL', 'https://effia.atlassian.net')}/browse/{issue.key}|{issue.key}>\n"
        f"   Type      : {f.issuetype.name}\n"
        f"   Status    : {f.status.name}\n"
        f"   Priority  : {getattr(f.priority, 'name', 'None')}\n"
        f"   Assignee  : {assignee}\n"
        f"   Reporter  : {reporter}\n"
        f"   Created   : {f.created[:10]}\n"
        f"   Updated   : {f.updated[:10]}\n"
        f"   Description: {(f.description or 'No description')[:200]}\n"
    )
 
 