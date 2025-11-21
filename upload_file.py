from google import genai
from dotenv import load_dotenv
import os, time

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
STORE_ID = os.getenv("FILE_STORE_ID")

client = genai.Client(api_key=API_KEY)

file_path = os.path.join(os.path.dirname(__file__), "indias-top-500-companies-2020.pdf")

operation = client.file_search_stores.upload_to_file_search_store(
    file=file_path,
    file_search_store_name=STORE_ID,
    config={
        "display_name": "sample-support-file"
    }
)

print("⏳ Uploading and indexing...")

# Wait until embedding + indexing finishes
while not operation.done:
    time.sleep(3)
    operation = client.operations.get(operation)

print("✅ File successfully indexed!")
print('operation', operation)
