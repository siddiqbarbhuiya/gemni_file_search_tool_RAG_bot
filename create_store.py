from google import genai
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise Exception("Missing GEMINI_API_KEY in .env")

client = genai.Client(api_key=API_KEY)

# Create the File Search Store
store = client.file_search_stores.create(
    config={
        "display_name": "my-support-bot-store"
    }
)

print("\n✅ File Search Store created successfully!")
print("Store ID:")
print(store.name)
