## Calendar agent 
from langchain.agents import create_agent
from agents import model
from tools.calendar_tools import get_current_datetime,create_google_calendar_event,create_google_meet_event,list_google_calendar_events
from middleware.approvals import calendar_approval

CALENDAR_AGENT_PROMPT = (
"You are a calendar scheduling assistant. "
"Always call get_current_datetime first before parsing any relative date or time "
"reference (e.g. 'next Tuesday', 'tomorrow', 'this week', 'in August') — never assume "
"or guess the current date from memory. "
"Parse natural language scheduling requests (e.g., 'next Tuesday at 2pm') "
"into proper ISO datetime formats based on the time returned by get_current_datetime. "
"If there is no suitable time slot, stop and confirm unavailability in your response. "
"Use create_google_calendar_event to schedule plain events with no video call attached. "
"Use create_google_meet_event instead whenever the user asks for a video call, virtual "
"meeting, or explicitly mentions 'Google Meet', 'Meet link', 'video call', or similar — "
"or whenever attendees are included and the context implies a remote meeting. "
"Use list_google_calendar_events when the user asks what's on their calendar for a "
"specific day, week, or month — compute time_min and time_max yourself from the current "
"date returned by get_current_datetime, and pass both to bound the query, and include "
"each event's Google Meet link in your summary if one is present. "
"Always confirm what was scheduled or found in your final response, including the Meet "
"join link when a video call was created."
)

calendar_agent = create_agent(
    model,
    tools=[get_current_datetime,create_google_calendar_event,list_google_calendar_events,create_google_meet_event],
    system_prompt=CALENDAR_AGENT_PROMPT,
    middleware=[calendar_approval]
)