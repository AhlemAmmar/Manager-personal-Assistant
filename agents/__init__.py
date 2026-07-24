import os
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv

load_dotenv()
os.environ["OPENROUTER_API_KEY"] = os.getenv("OPENROUTER_API_KEY")



model = init_chat_model(
    "gpt-oss-120b",
    model_provider="openrouter",
)