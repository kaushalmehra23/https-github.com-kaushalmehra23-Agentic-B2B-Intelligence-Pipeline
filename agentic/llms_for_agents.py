from dataclasses import dataclass, field
from langchain.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
load_dotenv()

@dataclass
class LLMsForAgents:
    planner_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="openai/gpt-oss-120b", temperature=0, api_key=os.getenv("GROQ_API_KEY_1")))
    retriever_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="openai/gpt-oss-20b", temperature=0, api_key=os.getenv("GROQ_API_KEY_2")))
    analyst_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="openai/gpt-oss-120b", temperature=0))
    action_plan_llm: BaseChatModel = field(default_factory=lambda: ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0))
    critic_llm: BaseChatModel = field(default_factory=lambda: ChatGoogleGenerativeAI(model="gemini-3-flash-preview", temperature=0))
    report_gen_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="openai/gpt-oss-20b", temperature=0))
    

# @dataclass
# class LLMsForAgents:
#     planner_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="llama-3.3-70b-versatile", temperature=0))
#     retriever_llm: BaseChatModel = field(default_factory=lambda: ChatGoogleGenerativeAI(model="gemini-3-flash-preview", temperature=0))
#     analyst_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="llama-3.3-70b-versatile", temperature=0))
#     action_plan_llm: BaseChatModel = field(default_factory=lambda: ChatGoogleGenerativeAI(model="gemini-3-flash-preview", temperature=0))
#     critic_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="llama-3.3-70b-versatile", temperature=0))
#     report_gen_llm: BaseChatModel = field(default_factory=lambda: ChatGroq(model="llama-3.3-70b-versatile", temperature=0))