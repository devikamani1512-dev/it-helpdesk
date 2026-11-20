from typing import Literal
from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate
from app.llm import groq, gemini

class Classification(BaseModel):
    category: Literal["Network", "Software", "Account", "Hardware", "Security", "Other"]
    severity: Literal["Low", "Medium", "High", "Critical"]
    reason: str

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an IT helpdesk triage agent. Classify the issue. "
               "Critical = many users or business stopped, High = security risk or user fully blocked, "
               "Medium = partial impact, Low = minor inconvenience."),
    ("human", "{issue}"),
])

chain = prompt | groq.with_structured_output(Classification).with_fallbacks(
    [gemini.with_structured_output(Classification)]
)

def classify(issue: str) -> Classification:
    return chain.invoke({"issue": issue})

if __name__ == "__main__":
    for q in ["VPN work aagala",
              "I clicked a link in a weird email and entered my password",
              "printer not printing"]:
        print(q, "->", classify(q))