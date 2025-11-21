# Gemini RAG Search App

This small FastAPI app uses Google Gemini with a File Search store (RAG). If the file store can't answer a question, the app falls back to Gemini's general knowledge.

## Steps to set up and run

1. Get a Gemini API key
   - Visit Google AI Studio (https://ai.google/studio) and generate an API key for Gemini.
   - Save the key in your project's `.env` file as:
     GEMINI_API_KEY=your_gemini_api_key_here

2. Create a File Search Store
   - Run the helper script to create/upload your documents and obtain the store ID:

     python create_store.py

   - The script will print or return a `STORE_ID` (File Search Store name/ID). Save it in `.env`:

     FILE_STORE_ID=your_store_id_here

3. Install dependencies

   It's recommended to use a virtual environment.

   On Windows PowerShell:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Run the app

   ```powershell
   uvicorn main:app --reload
   ```

5. Open the UI

   Visit http://127.0.0.1:8000/ to use the minimal frontend in `static/index.html`.

## Notes and troubleshooting

- Ensure `.env` is in the project root and contains both `GEMINI_API_KEY` and `FILE_STORE_ID`.
- If you get API errors, verify the key permissions in Google AI Studio and network connectivity.
- `create_store.py` should contain the logic to upload documents and print/return the created store ID. If it doesn't, open the file and check how it outputs the ID.

## Security

- Do not commit your `.env` file with secrets to source control.

## Contact

If you need help wiring `create_store.py` or automating environment variable persistence, I can update the repo to print the store ID or to write `.env` automatically (optional).
