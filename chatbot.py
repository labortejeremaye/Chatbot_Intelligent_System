import streamlit as st
import pandas as pd
import google.generativeai as genai
import matplotlib.pyplot as plt

# ==========================================
# --- 1. CONFIGURATION (HARDCODED) ---
# ==========================================
# [ACTION REQUIRED] REPLACE WITH YOUR ACTUAL API KEY
API_KEY = "AIzaSyBNE0fk_jPs1t4ChQFHCZpiYg2M8TcMQ6E"

# [ACTION REQUIRED] Ensure this file exists in the same folder
DATASET_FILENAME = "1900_2021_DISASTERS.xlsx - emdat data.csv"

# ==========================================
# --- 2. PAGE & UI SETUP ---
# ==========================================
st.set_page_config(
    page_title="Disaster Analytics AI",
    page_icon="🌪️",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Custom CSS to hide Streamlit branding and make it look like a standalone app
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stChatInput {padding-bottom: 20px;}
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# --- 3. HELPER FUNCTIONS ---
# ==========================================

@st.cache_data
def load_data(filepath):
    """Loads and preprocesses the dataset."""
    try:
        df = pd.read_csv(filepath)
        # Convert numeric columns safely
        numeric_cols = ['Total Deaths', "Total Damages ('000 US$)", 'No Injured', 'Year']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        return df
    except FileNotFoundError:
        return None

def get_gemini_code(query, columns):
    """Generates Python code using Gemini API."""
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    Role: Expert Python Data Analyst.
    Task: Write Python code to answer the user's question about a DataFrame `df`.
    
    DataFrame Columns: {columns}
    User Question: "{query}"
    
    Requirements:
    1. Use the variable `df`.
    2. If the answer is a number/text, assign it to string variable `final_answer`.
    3. If a plot is requested:
       - Use `plt.figure()` to create a chart.
       - Assign the figure object to variable `plot_fig`. (e.g. plot_fig = plt.gcf())
       - Set `final_answer` to "Here is the visualization you requested."
    4. Handle 'Total Damages (\'000 US$)' correctly (it is in thousands).
    5. RETURN ONLY EXECUTABLE PYTHON CODE. NO MARKDOWN.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text
        # Strip markdown if present
        if "```python" in text:
            text = text.split("```python")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        return text.strip()
    except Exception as e:
        return None

# ==========================================
# --- 4. APP LOGIC ---
# ==========================================

# Load Data
df = load_data(DATASET_FILENAME)

# --- SIDEBAR DASHBOARD ---
with st.sidebar:
    st.title("📊 Data Dashboard")
    
    if df is not None:
        st.success(f"**Status:** Online 🟢")
        st.markdown(f"**Records:** {len(df):,}")
        st.markdown(f"**Year Range:** {int(df['Year'].min())} - {int(df['Year'].max())}")
        
        with st.expander("📂 View Available Columns"):
            st.code("\n".join(df.columns), language="text")
            
        if st.button("🗑️ Clear Chat History"):
            st.session_state.messages = []
            st.rerun()
    else:
        st.error("**Status:** Offline 🔴")
        st.warning(f"File '{DATASET_FILENAME}' not found.")

# --- MAIN CHAT INTERFACE ---
st.title("🌪️ Global Disaster Analytics")
st.caption("Powered by Gemini AI • Historical Data Analysis (1900-2021)")

# Security Check
if "YOUR_ACTUAL" in API_KEY:
    st.error("🚨 **Configuration Error**: Please update the `API_KEY` in the code.")
    st.stop()

if df is None:
    st.stop()

# Initialize History
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! I am ready to analyze the disaster dataset. Ask me anything!"}]

# Display Chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "plot" in msg:
            st.pyplot(msg["plot"])

# Input Handling
if user_query := st.chat_input("Ex: 'What was the deadliest earthquake in 2010?'"):
    
    # 1. Show User Message
    st.chat_message("user").markdown(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})
    
    # 2. Process with AI
    with st.chat_message("assistant"):
        with st.spinner("Analyzing data..."):
            
            # Generate Code
            code_snippet = get_gemini_code(user_query, list(df.columns))
            
            if code_snippet:
                # Execution Environment
                # REMOVED seaborn from here
                local_env = {'df': df, 'pd': pd, 'plt': plt}
                
                try:
                    exec(code_snippet, {}, local_env)
                    
                    # Retrieve Results
                    answer = local_env.get('final_answer', "Analysis complete, but no specific answer was generated.")
                    fig = local_env.get('plot_fig', None)
                    
                    # Show Result
                    st.markdown(answer)
                    if fig:
                        st.pyplot(fig)
                    
                    # Save to History
                    response_data = {"role": "assistant", "content": answer}
                    if fig:
                        response_data["plot"] = fig
                    st.session_state.messages.append(response_data)
                    
                except Exception as e:
                    error_msg = f"⚠️ I encountered an error while calculating that.\n\n`{str(e)}`"
                    st.error(error_msg)
            else:
                st.error("⚠️ Connection error with Gemini API.")