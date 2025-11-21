# import os
# from google import genai
# from dotenv import load_dotenv

# # Load environment variables from .env (assuming you run this script in the same environment)
# load_dotenv()

# # --- Configuration ---
# # These variables must be set in your .env file or environment
# API_KEY = os.getenv("GEMINI_API_KEY")
# STORE_ID = os.getenv("FILE_STORE_ID")

# if not API_KEY:
#     raise Exception("❌ GEMINI_API_KEY not found in environment variables.")

# if not STORE_ID:
#     raise Exception("❌ FILE_STORE_ID not found in environment variables. Please set it to your File Search Store Name (e.g., 'fileSearchStores/your-id-here').")

# def list_store_files(store_name: str):
#     """
#     Retrieves and prints a list of all Document resources and their details
#     that are currently imported into the specified File Search Store.

#     Args:
#         store_name: The resource name of the File Search Store
#                     (e.g., 'fileSearchStores/xxxxxxxx').
#     """
#     print(f"--- Connecting to File Search Store: {store_name} ---")

#     try:
#         # Initialize the client
#         client = genai.Client(api_key=API_KEY)
        
#         # FIX: The previous method 'get_files' caused an error. 
#         # The correct method for listing resources nested under a store is usually
#         # to use the 'documents' sub-resource and pass the store name as the parent.
#         files_iterator = client.file_search_stores.documents.list(parent=store_name)
        
#         files_found = 0
        
#         # The iterator returns Document objects associated with the store
#         for document in files_iterator:
#             files_found += 1
#             print("\nDocument Found:")
#             # Note: Document objects often use 'display_name' and 'name'
#             print(f"  > Display Name: {document.display_name}")
#             print(f"  > Resource Name: {document.name}")
            
#             # FIX: The attribute for the processing state changed from 
#             # 'document.file_status.state' to simply 'document.state' in the latest SDK.
#             # We access the state directly to fix the AttributeError.
#             print(f"  > State: {document.state}")

#             print(f"  > Create Time: {document.create_time}")
            
#             # Print custom metadata if available
#             if document.custom_metadata:
#                 print("  > Custom Metadata:")
#                 # Custom metadata is a list of key/value objects
#                 for metadata_item in document.custom_metadata:
#                     print(f"    - {metadata_item.key}: {metadata_item.string_value}")
                
#         if files_found == 0:
#             print("\n✅ Store is empty. No documents found in this File Search Store.")
#         else:
#             print(f"\n--- Successfully listed {files_found} document(s) in the store. ---")


#     except Exception as e:
#         print(f"\n❌ ERROR: Failed to retrieve documents.")
#         # Check for common errors
#         if "NotFound" in str(e):
#             print(f"   Check your STORE_ID: The store '{store_name}' might not exist or the ID is incorrect.")
#         else:
#             print(f"   Details: {e}")

# if __name__ == "__main__":
#     list_store_files(STORE_ID)



import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables from .env (assuming you run this script in the same environment)
load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
STORE_NAME = os.getenv("FILE_STORE_ID")

if not API_KEY:
    raise Exception("❌ GEMINI_API_KEY not found in environment variables.")

# Use the full resource name for the store (e.g., 'fileSearchStores/mysupportbotstore-...')
if not STORE_NAME or not STORE_NAME.startswith("fileSearchStores/"):
    raise Exception("❌ FILE_STORE_ID not found or incorrectly formatted. Please set it to the full File Search Store Resource Name (e.g., 'fileSearchStores/your-id-here').")

def extract_and_print_citations(response: types.GenerateContentResponse, document_name: str):
    """
    Safely extracts and prints grounding sources (citations) regardless of SDK version differences.
    """
    try:
        # 1. Try the standard attribute used in recent versions
        sources = response.candidates[0].grounding_metadata.grounding_attributions
        
        if not sources:
            # Check for alternate structures if grounding_attributions exists but is empty/None
            sources = getattr(response.candidates[0].grounding_metadata, 'attributions', [])
            
    except AttributeError:
        # 2. Fallback to trying alternate attribute names if 'grounding_attributions' failed
        sources = getattr(response.candidates[0].grounding_metadata, 'attributions', [])
    except IndexError:
        # No candidates or grounding_metadata present
        sources = []

    if sources:
        print("\n[Grounding Sources Used (Citations)]")
        # Sources are often a list of objects with a 'web' property
        for i, source in enumerate(sources):
            # Attempt to access source details safely
            uri = getattr(source, 'uri', None) or (getattr(source, 'web', {}).uri if getattr(source, 'web', None) else None)
            title = getattr(source, 'title', None) or (getattr(source, 'web', {}).title if getattr(source, 'web', None) else f"Document: {document_name.split('/')[-1]}")
            
            print(f"  Source {i+1}: {title} ({uri or 'Internal Document'})")
    else:
        print("\n[Note: Model used the document content, but no citation details were explicitly returned.]")


def summarize_document_content(client: genai.Client, document_name: str, store_name: str):
    """
    Uses the Gemini model with File Search grounding to summarize the content
    of a specific document within the store.
    """
    print(f"--- Requesting Summary for: {document_name} ---")

    # We ask the model to summarize the content, forcing it to use the store
    # and specifically the content related to the document's display name.
    # We use the document name as a strong hint for the grounding system.
    prompt = (
        f"Analyze the content of the file associated with resource name '{document_name}'. "
        f"Provide a concise, 3-sentence summary of the main topics and instructions found in this document."
    )
    
    # Configure the call to use the File Search tool for grounding
    config = types.GenerateContentConfig(
        tools=[
            types.Tool(
                file_search=types.FileSearch(
                    file_search_store_names=[store_name]
                )
            )
        ]
    )

    # Implement basic retry logic with exponential backoff for robustness
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[prompt],
                config=config,
            )
            
            # Print the generated summary
            print("\n✅ GENERATED SUMMARY:")
            print("------------------------------------------")
            print(response.text)
            print("------------------------------------------")

            # Extract and print citations using the robust function
            extract_and_print_citations(response, document_name)
            
            return
        
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                print(f"⚠️ API Error on attempt {attempt + 1}: {e}. Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                print(f"❌ Failed to generate summary after {max_retries} attempts.")
                print(f"   Final Error: {e}")
                return

def list_and_summarize_files(store_name: str):
    """
    Retrieves the list of documents and then calls the Gemini model to summarize each one.
    """
    print(f"--- Connecting to File Search Store: {store_name} ---")

    try:
        client = genai.Client(api_key=API_KEY)
        files_iterator = client.file_search_stores.documents.list(parent=store_name)
        
        documents = list(files_iterator)
        files_found = len(documents)
        
        if files_found == 0:
            print("\n✅ Store is empty. No documents found in this File Search Store.")
            return

        print(f"\n--- Successfully listed {files_found} document(s) in the store. ---")

        for i, document in enumerate(documents):
            print(f"\n================ DOCUMENT {i+1}/{files_found} ================")
            
            # These are the attributes confirmed to be present in the Document object
            print(f"  > Display Name: {document.display_name}")
            print(f"  > Resource Name: {document.name}")
            print(f"  > State: {document.state}")
            print(f"  > Create Time: {document.create_time}")
            
            # Call the function to get the content summary from the model
            summarize_document_content(client, document.name, store_name)
            
            print("==========================================================")
            
    except Exception as e:
        print(f"\n❌ ERROR: An unexpected error occurred.")
        print(f"   Details: {e}")

if __name__ == "__main__":
    list_and_summarize_files(STORE_NAME)