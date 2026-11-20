import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

groq = ChatGroq(model=os.getenv("GROQ_MODEL"), temperature=0)
gemini = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"), temperature=0)

llm = groq.with_fallbacks([gemini])
