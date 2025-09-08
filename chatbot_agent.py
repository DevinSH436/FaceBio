import os
import pandas as pd
from langchain.llms import Ollama
from langchain_experimental.agents import create_pandas_dataframe_agent
from langchain.agents.agent import AgentExecutor  
from langchain.agents.agent_types import AgentType

def load_attendance_data():
    data_frames = []
    for file in os.listdir("attendance"):
        if file.endswith(".csv"):
            date = file.replace(".csv", "").split("_")[-1]
            df = pd.read_csv(os.path.join("attendance", file))
            df["Date"] = date
            data_frames.append(df)
    if data_frames:
        return pd.concat(data_frames, ignore_index=True)
    return pd.DataFrame()

def run_chatbot_query(query: str) -> str:
    df = load_attendance_data()

    if df.empty:
        return "No attendance records found."

    llm = Ollama(model="llama3")

    agent = create_pandas_dataframe_agent(
        llm,
        df,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=False,
        handle_parsing_errors=True,         
        allow_dangerous_code=True  
    )

    if isinstance(agent, AgentExecutor):
        agent.max_iterations = None
        agent.max_execution_time = None

    try:
        response = agent.run(query)
    except Exception as e:
        response = f"Error: {e}"

    return str(response)
