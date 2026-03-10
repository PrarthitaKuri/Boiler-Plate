import os
from dotenv import load_dotenv
from crewai import Agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

# llm = ChatGoogleGenerativeAI(
#     model="gemini-2.5-flash",
#     temperature=0.5
# )

# prompt = ChatPromptTemplate.from_template('{topic}')
# chain = prompt | llm | StrOutputParser()

# response = chain.invoke({"topic":"Say hello world"})

# print(response)

project_manager = Agent(
    #* Role, goal, backstory, llm, verbose 
    role="Project Risk Manager",
    goal="Identify, analyze, and summarize overall project risks",
    backstory="You are an experienced senior AI risk strategist who is responsible for identifying financial, operational, and market risks in large scale projects. ",
    llm="gemini/gemini-2.5-flash",
    verbose=True
)