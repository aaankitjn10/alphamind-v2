import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch

load_dotenv()

def get_llm(temperature: float = 0.3):
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        groq_api_key=os.getenv("GROQ_API_KEY"),
        temperature=temperature,
        max_tokens=4000,
    )

def get_search_tool(max_results: int = 5):
    return TavilySearch(
        max_results=max_results,
        api_key=os.getenv("TAVILY_API_KEY"),
    )