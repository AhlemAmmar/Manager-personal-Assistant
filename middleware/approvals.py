from langchain.agents.middleware import HumanInTheLoopMiddleware

calendar_approval = HumanInTheLoopMiddleware(
    interrupt_on={"create_calendar_event": True,"create_google_calendar_event":True,"create_google_meet_event":True},
    description_prefix="Calendar event pending approval",
)

email_approval = HumanInTheLoopMiddleware(
    interrupt_on={"send_email": True},
    description_prefix="Outbound email pending approval",
)

tasks_approval = HumanInTheLoopMiddleware(
interrupt_on={
"create_issue":True
},
description_prefix="Jira Tasks creation pending approval"
)