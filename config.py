import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
SUPPORT_CHANNEL_ID = "-4611186451"
WAITING_FOR_MESSAGE = 1
WAITING_FOR_ADMIN_REPLY = 2
