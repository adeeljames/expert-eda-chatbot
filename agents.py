import os
import pandas as pd
import matplotlib.pyplot as plt
import io
from typing import TypedDict, Annotated, List, Union
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

load_dotenv()

# Define the state of the graph
class AgentState(TypedDict):
    messages: List[BaseMessage]
    df: pd.DataFrame
    last_code: str
    last_output: str
    chart_buffer: io.BytesIO
    analysis_report: List[str]

# Initialize the LLM
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    groq_api_key=os.environ.get("GROQ_API_KEY")
)

def data_analyst_node(state: AgentState):
    """Analyses the dataframe using pandas."""
    df = state['df']
    messages = state['messages']
    
    # Construct a prompt with df info
    df_info = f"DataFrame Columns: {df.columns.tolist()}\nHead:\n{df.head().to_string()}"
    prompt = f"""You are an expert Data Analyst. Given the following data info:
{df_info}

The user asks: {messages[-1].content}

Generate Python code using 'df' to answer the question. 
Return ONLY the code inside triple backticks like this:
```python
# your code
result = df.describe()
print(result)
```
Focus on statistics, filtering, and data inspection."""

    response = llm.invoke([HumanMessage(content=prompt)])
    code = response.content.split("```python")[1].split("```")[0].strip()
    
    # Execute code securely (for demo purposes, using exec)
    # In a real app, use a sandboxed environment
    output_buffer = io.StringIO()
    try:
        local_vars = {'df': df}
        exec(code, {}, local_vars)
        state['last_output'] = str(local_vars.get('result', 'Execution finished.'))
    except Exception as e:
        state['last_output'] = f"Error: {str(e)}"
    
    state['last_code'] = code
    state['analysis_report'].append(f"Query: {messages[-1].content}\nCode: {code}\nOutput: {state['last_output']}")
    
    return state

def chart_generator_node(state: AgentState):
    """Generates charts using matplotlib."""
    df = state['df']
    messages = state['messages']
    
    prompt = f"""You are a Data Visualization expert. 
DataFrame Columns: {df.columns.tolist()}

The user wants a chart for: {messages[-1].content}

Generate Python code using 'df' and 'plt' (matplotlib.pyplot).
The code MUST save the figure to a buffer like this:
```python
import io
plt.figure()
df['column'].hist()
buf = io.BytesIO()
plt.savefig(buf, format='png')
buf.seek(0)
result_buf = buf
```
Return ONLY the code inside triple backticks."""

    response = llm.invoke([HumanMessage(content=prompt)])
    code = response.content.split("```python")[1].split("```")[0].strip()
    
    try:
        local_vars = {'df': df, 'plt': plt, 'io': io}
        exec(code, {}, local_vars)
        state['chart_buffer'] = local_vars.get('result_buf')
    except Exception as e:
        print(f"Chart Error: {e}")
    
    state['last_code'] = code
    return state

def orchestrator_router(state: AgentState):
    """Routes to data_analyst or chart_generator."""
    query = state['messages'][-1].content.lower()
    if any(word in query for word in ['plot', 'chart', 'graph', 'histogram', 'visualize']):
        return "chart_generator"
    return "data_analyst"

# Build the graph
workflow = StateGraph(AgentState)

workflow.add_node("data_analyst", data_analyst_node)
workflow.add_node("chart_generator", chart_generator_node)

workflow.set_conditional_entry_point(
    orchestrator_router,
    {
        "data_analyst": "data_analyst",
        "chart_generator": "chart_generator"
    }
)

workflow.add_edge("data_analyst", END)
workflow.add_edge("chart_generator", END)

app_graph = workflow.compile()
