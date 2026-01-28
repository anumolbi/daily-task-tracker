import streamlit as st
import pandas as pd
import os
import requests  # Handles the Telegram connection
from datetime import date

# --- CONFIGURATION ---
CSV_FILE = 'my_tasks.csv'
st.set_page_config(page_title="Analyst Master Tracker", layout="wide")
st.title("📊 Analyst Master Tracker")

# --- 1. LOAD & SETUP DATA ---
def load_data():
    if not os.path.exists(CSV_FILE):
        # Create the Master Schema if file doesn't exist
        df = pd.DataFrame(columns=["Date", "Deadline", "Task", "Category", "Priority", "Notes", "Status"])
        df.to_csv(CSV_FILE, index=False)
        return df
    else:
        df = pd.read_csv(CSV_FILE)
        # Fix date column type: Convert strings to actual Date objects
        if 'Deadline' in df.columns:
            df['Deadline'] = pd.to_datetime(df['Deadline'], errors='coerce').dt.date
        return df

df = load_data()

# --- TELEGRAM FUNCTION ---
def send_telegram(token, chat_id, dataframe):
    # Filter for pending tasks
    pending = dataframe[dataframe['Status'] != "Done"]
    if pending.empty:
        return "No pending tasks! Relax. 🌴"
    
    # Build the message
    msg = [f"🚀 *DAILY BRIEFING* ({date.today()})\n"]
    for _, row in pending.iterrows():
        icon = "🔴" if row['Priority'] == "High" else "⚪"
        # Handle cases where deadline might be NaT (Not a Time)
        deadline_str = row['Deadline'] if pd.notna(row['Deadline']) else "No Date"
        
        line = f"{icon} *{row['Task']}*\n   📅 Due: {deadline_str}"
        msg.append(line)
    
    final_text = "\n".join(msg)
    
    # Send to Telegram API
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    params = {"chat_id": chat_id, "text": final_text, "parse_mode": "Markdown"}
    
    try:
        resp = requests.get(url, params=params)
        if resp.status_code == 200:
            return "Message Sent Successfully! 📲"
        else:
            return f"Error: {resp.text}"
    except Exception as e:
        return f"Connection Failed: {e}"

# --- 2. SIDEBAR ---
with st.sidebar:
    st.header("1️⃣ Add New Task")
    with st.form("new_task_form", clear_on_submit=True):
        task = st.text_input("Task Description")
        col1, col2 = st.columns(2)
        with col1:
            cat = st.selectbox("Category", ["Deep Work", "Meetings", "Admin", "Learning", "Personal"])
            prio = st.selectbox("Priority", ["High", "Medium", "Low"])
        with col2:
            dead = st.date_input("Deadline", value=date.today())
            status = st.selectbox("Status", ["Pending", "In Progress"])
        
        notes = st.text_area("Notes / Links")
        submitted = st.form_submit_button("Add Task")
        
        if submitted and task:
            new_entry = pd.DataFrame({
                "Date": [date.today()],
                "Deadline": [dead],
                "Task": [task],
                "Category": [cat],
                "Priority": [prio],
                "Notes": [notes],
                "Status": [status]
            })
            new_entry.to_csv(CSV_FILE, mode='a', header=False, index=False)
            st.success("Task Added!")
            st.rerun()

    st.divider()
    
    # --- TELEGRAM SECTION (UPDATED FOR CLOUD SECRETS) ---
    st.header("📲 Mobile Sync")
    
    # 1. Try to get keys from Cloud Secrets
    # We use .get() so it doesn't crash if you run it locally without secrets
    # It checks if secrets exist; if not, it returns an empty string ""
    secret_token = st.secrets.get("TG_TOKEN", "") if "TG_TOKEN" in st.secrets else ""
    secret_chat = st.secrets.get("TG_CHAT_ID", "") if "TG_CHAT_ID" in st.secrets else ""

    # 2. Create the inputs, but pre-fill them with the secrets!
    tg_token = st.text_input("Bot Token", value=secret_token, type="password")
    tg_chat = st.text_input("Chat ID", value=secret_chat)
    
    if st.button("Send to Telegram"):
        if tg_token and tg_chat:
            result = send_telegram(tg_token, tg_chat, df)
            if "Error" in result:
                st.error(result)
            else:
                st.success(result)
        else:
            st.warning("Keys missing! Check Secrets or type them manually.")

# --- 3. DASHBOARD ---
tab1, tab2 = st.tabs(["📋 Manage Tasks", "📈 Analyst Dashboard"])

with tab1:
    st.subheader("Your Workspace")
    show_all = st.checkbox("Show Completed Tasks", value=False)
    
    if not df.empty:
        display_df = df if show_all else df[df['Status'] != "Done"]
        
        edited_df = st.data_editor(
            display_df,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "Status": st.column_config.SelectboxColumn("Status", options=["Pending", "In Progress", "Done"], required=True),
                "Priority": st.column_config.SelectboxColumn("Priority", options=["High", "Medium", "Low"], required=True),
                "Deadline": st.column_config.DateColumn("Deadline", format="YYYY-MM-DD", step=1),
                "Notes": st.column_config.TextColumn(width="medium")
            },
            key="main_editor"
        )
        
        if st.button("💾 Save Changes", type="primary"):
            if not show_all:
                done_rows = df[df['Status'] == "Done"]
                final_save = pd.concat([edited_df, done_rows], ignore_index=True)
            else:
                final_save = edited_df
            final_save.to_csv(CSV_FILE, index=False)
            st.success("Updated!")
            st.rerun()
    else:
        st.info("No tasks yet!")

with tab2:
    if not df.empty:
        st.subheader("Productivity Analytics")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total", len(df))
        col2.metric("Done", len(df[df['Status'] == "Done"]))
        col3.metric("Pending", len(df[df['Status'] != "Done"]))
        st.bar_chart(df['Category'].value_counts())