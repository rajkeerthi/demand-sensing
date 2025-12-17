import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pathlib import Path

# 1. Force find the .env file
env_path = Path('.') / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

# 2. Get Key
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("[ERROR] Python cannot find GOOGLE_API_KEY.")
else:
    # Mask key for safety
    safe_key = f"{api_key[:5]}...{api_key[-4:]}"
    print(f"[SUCCESS] API Key loaded: {safe_key}")

    # 3. Test Actual Connection
    try:
        print("[INFO] Attempting to connect to Gemini...")
        llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=api_key
        )
        response = llm.invoke("Hello")
        
        # Force conversion to string and strip weird characters just in case
        clean_response = str(response.content).encode('ascii', 'ignore').decode('ascii')
        
        print(f"[SUCCESS] Connection works! Gemini replied: {clean_response}")
    except Exception as e:
        print(f"[ERROR] Connection Failed: {e}")