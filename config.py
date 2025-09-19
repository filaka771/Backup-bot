import os
from dotenv import load_dotenv

load_dotenv()

TOKEN              = os.getenv("TOKEN")
TOPIC_ID           = os.getenv("TOPIC_ID")
JSON_BACKUP        = os.getenv("JSON_BACKUP")
SENDING_DELAY      = os.getenv("SENDING_DELAY")
HTML_BACKUP_FOLDER = os.getenv("HTML_BACKUP_FOLDER")
