from langchain.agents.middleware import HumanInTheLoopMiddleware

calendar_approval = HumanInTheLoopMiddleware(
    interrupt_on={"create_calendar_event": True},
    description_prefix="Calendar event pending approval",
)

email_approval = HumanInTheLoopMiddleware(
    interrupt_on={"send_email": True},
    description_prefix="Outbound email pending approval",
)