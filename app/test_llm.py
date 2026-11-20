from app.llm import llm, gemini
print("Groq/fallback:", llm.invoke("Say hi in one line").text)
print("Gemini:", gemini.invoke("Say hi in one line").text)