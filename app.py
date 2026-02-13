import streamlit as st
import pandas as pd
from agents import app_graph
from utils import generate_pdf_report
from langchain_core.messages import HumanMessage
import io

st.set_page_config(page_title="Expert EDA Chatbot", layout="wide")

st.title("🚀 Expert EDA Chatbot")
st.markdown("Upload your dataset and ask questions. I'll analyze it and generate charts!")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "df" not in st.session_state:
    st.session_state.df = None
if "analysis_log" not in st.session_state:
    st.session_state.analysis_log = []

with st.sidebar:
    st.header("Settings")
    uploaded_file = st.file_uploader("Upload CSV/Excel", type=["csv", "xlsx"])
    if uploaded_file:
        if uploaded_file.name.endswith('.csv'):
            st.session_state.df = pd.read_csv(uploaded_file)
        else:
            st.session_state.df = pd.read_excel(uploaded_file)
        st.success("File uploaded!")
        
    if st.session_state.df is not None:
        st.write("### Data Preview")
        st.dataframe(st.session_state.df.head())
        
        if st.button("Generate Final Report"):
            pdf_bytes = generate_pdf_report(st.session_state.analysis_log)
            st.download_button(
                label="Download PDF Report",
                data=pdf_bytes,
                file_name="eda_report.pdf",
                mime="application/pdf"
            )
        
        st.write("---")
        st.write("### Agent Workflow")
        try:
            # Attempt to get the graph as an image
            graph_img = app_graph.get_graph().draw_mermaid_png()
            st.image(graph_img)
        except Exception:
            st.info("Workflow graph (ASCII):")
            st.code(app_graph.get_graph().draw_ascii())

# Chat Interface
if st.session_state.df is not None:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "chart" in message:
                st.image(message["chart"])

    if prompt := st.chat_input("Ask something about your data..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing..."):
                initial_state = {
                    "messages": [HumanMessage(content=prompt)],
                    "df": st.session_state.df,
                    "last_code": "",
                    "last_output": "",
                    "chart_buffer": None,
                    "analysis_report": []
                }
                
                final_state = app_graph.invoke(initial_state)
                
                response_content = ""
                chart_img = None
                
                if final_state.get('chart_buffer'):
                    chart_img = final_state['chart_buffer']
                    st.image(chart_img)
                    response_content = "I've generated the chart for you!"
                else:
                    response_content = final_state.get('last_output', "Processed analysis.")
                    st.markdown(f"```python\n{final_state.get('last_code')}\n```")
                    st.write(response_content)
                
                if final_state['analysis_report']:
                    st.session_state.analysis_log.extend(final_state['analysis_report'])
                
                msg_data = {"role": "assistant", "content": response_content}
                if chart_img:
                    msg_data["chart"] = chart_img
                st.session_state.messages.append(msg_data)
else:
    st.info("Please upload a file to start the conversation.")

# Styling
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
        color: #ffffff;
    }
</style>
""", unsafe_allow_html=True)
