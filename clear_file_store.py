import os
import time
from google import genai
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
STORE_NAME = os.getenv("FILE_STORE_ID")

if not API_KEY:
    raise Exception("❌ GEMINI_API_KEY not found in environment variables.")

# Ensure the store ID is present and correctly formatted
if not STORE_NAME or not STORE_NAME.startswith("fileSearchStores/"):
    raise Exception("❌ FILE_STORE_ID not found or incorrectly formatted. Please set it to the full File Search Store Resource Name (e.g., 'fileSearchStores/your-id-here').")

def clear_store_files(store_name: str):
    """
    Deletes all Document resources within the specified File Search Store.

    Args:
        store_name: The resource name of the File Search Store.
    """
    print(f"--- Attempting to clear File Search Store: {store_name} ---")

    # --- Safety Check ---
    confirmation = input(
        f"\n⚠️ WARNING: This will permanently DELETE ALL documents in {store_name}.\n"
        "Type 'YES' to proceed with deletion: "
    )
    if confirmation.strip().upper() != 'YES':
        print("\nOperation cancelled by user.")
        return

    try:
        client = genai.Client(api_key=API_KEY)
        
        # 1. List all documents
        print("\nScanning for documents to delete...")
        files_iterator = client.file_search_stores.documents.list(parent=store_name)
        documents = list(files_iterator)
        
        files_to_delete = len(documents)
        
        if files_to_delete == 0:
            print("\n✅ Store is already empty. No documents to delete.")
            return

        print(f"\nFound {files_to_delete} document(s) for deletion. Starting process...")
        
        # 2. Iterate and delete
        deleted_count = 0
        for i, document in enumerate(documents):
            document_name = document.name
            display_name = document.display_name
            
            print(f"[{i + 1}/{files_to_delete}] Deleting '{display_name}' ({document_name})...")
            
            # --- FIX: Removed 'force=True' as it caused an 'unexpected keyword argument' error. ---
            client.file_search_stores.documents.delete(name=document_name, config={'force': True})
            
            deleted_count += 1
            print(f"  -> SUCCESS.")
            
            # Rate limiting safety: sleep briefly between deletions
            time.sleep(0.5) 

        print(f"\n--- ✅ Store cleared successfully. Total documents deleted: {deleted_count}. ---")

    except Exception as e:
        print(f"\n❌ CRITICAL ERROR during store clearing.")
        print(f"   Details: {e}")
        print("   Note: Documents deleted before this error may still be gone. If the error is 'Cannot delete non-empty Document', your current SDK version may not support forced deletion.")

if __name__ == "__main__":
    clear_store_files(STORE_NAME)