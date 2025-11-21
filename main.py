# this only search through kb available

# import os
# from fastapi import FastAPI, Request
# from fastapi.responses import HTMLResponse, FileResponse
# from fastapi.staticfiles import StaticFiles
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from dotenv import load_dotenv
# from google import genai
# from google.genai import types # Import the types module for configuration

# # Load environment variables
# load_dotenv()

# # --- Configuration ---
# API_KEY = os.getenv("GEMINI_API_KEY")
# # Using the user's variable name, assuming this is the ID of the file or FileSet for RAG
# STORE_ID = os.getenv("FILE_STORE_ID") 

# if not API_KEY:
#     raise Exception("❌ GEMINI_API_KEY not found in .env")

# if not STORE_ID:
#     # Note: If this is an ID for a RAG file/fileset, it must be present for the tool to work.
#     # We will keep the user's check.
#     raise Exception("❌ FILE_STORE_ID not found in .env")

# app = FastAPI()

# # CORS (optional)
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Static files for index.html (Assuming a 'static' directory exists)
# app.mount("/static", StaticFiles(directory="static"), name="static")

# # Google client initialization (Only initialize once!)
# client = genai.Client(api_key=API_KEY)

# class ChatRequest(BaseModel):
#     """Defines the expected structure of the incoming JSON body."""
#     message: str
#     session_id: str = "default-session"

# sessions = {}  # Simple in-memory session memory

# # --------------------------
# # Root route → UI
# # --------------------------
# @app.get("/", response_class=HTMLResponse)
# async def root():
#     # Make sure you have a 'static/index.html' file
#     return FileResponse("static/index.html")


# # --------------------------
# # Chatbot Route
# # --------------------------
# @app.post("/chat")
# async def chat(request: ChatRequest):
#     # 1. Define the RAG tool configuration using the new SDK syntax
#     # FIX: Corrected the field name from 'file_set_ids' to 'file_search_store_names' 
#     # to match the Pydantic schema for types.FileSearch when using a File Search Store ID.
#     rag_tool_config = types.Tool(
#         file_search=types.FileSearch(
#             file_search_store_names=[STORE_ID]
#         )
#     )

#     try:
#         # 2. Use the correct method: client.models.generate_content
#         response = client.models.generate_content(
#             model="gemini-2.5-flash", 
#             # 3. Access the user's message correctly from the Pydantic model
#             contents=[request.message],
#             config=types.GenerateContentConfig(
#                 tools=[rag_tool_config]
#             )
#         )
        
#         # The response text is available at response.text
#         return {"answer": response.text}

#     except Exception as e:
#         print(f"An error occurred during Gemini API call: {e}")
#         # Return a user-friendly error message
#         return {"answer": f"Error: Failed to connect to the model or use the RAG tool. Details: {e}"}

# # --------------------------
# # Run: uvicorn main:app --reload
# # --------------------------



# when kb does not have the answer, gemini will use general knowledge

import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types # Import the types module for configuration

# Load environment variables
load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
# Using the user's variable name, assuming this is the ID of the file or FileSet for RAG
STORE_ID = os.getenv("FILE_STORE_ID") 

if not API_KEY:
    raise Exception("❌ GEMINI_API_KEY not found in .env")

if not STORE_ID:
    # Note: If this is an ID for a RAG file/fileset, it must be present for the tool to work.
    # We will keep the user's check.
    raise Exception("❌ FILE_STORE_ID not found in .env")

# --- System Instruction to guide model behavior ---
# The instruction is strengthened to explicitly mandate the use of general knowledge
# if the File Search tool fails to provide relevant grounding information.
SYSTEM_INSTRUCTION = (
    "You are a helpful and knowledgeable AI assistant. "
    "1. **Primary Goal (RAG):** When answering, always prioritize information found in the provided documents via the File Search tool. "
    "2. **Secondary Goal (General Knowledge Fallback):** If the File Search tool is unsuccessful or the topic is clearly outside the scope of the loaded documents, you MUST use your comprehensive general knowledge to provide a complete answer. DO NOT mention that you failed to find information in the File Search Store; simply answer the question directly."
)


app = FastAPI()

# CORS (optional)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for index.html (Assuming a 'static' directory exists)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Google client initialization (Only initialize once!)
client = genai.Client(api_key=API_KEY)

class ChatRequest(BaseModel):
    """Defines the expected structure of the incoming JSON body."""
    message: str
    session_id: str = "default-session"

sessions = {}  # Simple in-memory session memory

# --------------------------
# Root route → UI
# --------------------------
@app.get("/", response_class=HTMLResponse)
async def root():
    # Make sure you have a 'static/index.html' file
    return FileResponse("static/index.html")


# --------------------------
# Chatbot Route
# --------------------------
@app.post("/chat")
async def chat(request: ChatRequest):
    # 1. Define the RAG tool configuration using the new SDK syntax
    rag_tool_config = types.Tool(
        file_search=types.FileSearch(
            file_search_store_names=[STORE_ID]
        )
    )

    try:
        # 2. Use the correct method: client.models.generate_content
        # First attempt: ask the model with the File Search tool (RAG)
        rag_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[request.message],
            config=types.GenerateContentConfig(
                tools=[rag_tool_config],
                system_instruction=SYSTEM_INSTRUCTION
            )
        )

        # Heuristic: check if the RAG response contains evidence/citations from files.
        # The SDK may include metadata or citations; fall back to plain model if not present
        rag_text = getattr(rag_response, "text", None) or ""

        # Attempt to detect grounded file evidence. This is intentionally conservative:
        # - Some SDKs include a 'tool_responses' or 'auxiliary' field; check common patterns.
        has_file_evidence = False
        try:
            # Common SDK structures: check for any tool responses mentioning 'file' or 'source'
            raw = rag_response
            raw_str = str(raw)
            if "file" in raw_str.lower() or "source" in raw_str.lower() or "file_search" in raw_str.lower():
                has_file_evidence = True
        except Exception:
            has_file_evidence = False

        # If RAG returned something that looks grounded, return it. Otherwise, call Gemini directly.
        if rag_text.strip() and has_file_evidence:
            return {"answer": rag_text}

        # Fallback: call the model directly without tools (general knowledge)
        fallback_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[request.message],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION
            )
        )

        fallback_text = getattr(fallback_response, "text", None) or ""
        # Prefer the grounded answer if it exists; otherwise return fallback.
        final_answer = rag_text.strip() if rag_text.strip() else fallback_text
        return {"answer": final_answer}

    except Exception as e:
        print(f"An error occurred during Gemini API call: {e}")
        # Return a user-friendly error message
        return {"answer": f"Error: Failed to connect to the model or use the RAG tool. Details: {e}"}

# --------------------------
# Run: uvicorn main:app --reload
# --------------------------