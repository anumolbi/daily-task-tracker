import streamlit as st
import pandas as pd
import os
from datetime import date, timedelta

# --- CONFIGURATION ---
CSV_FILE = 'my_tasks.csv'
st.set_page_config(page_title="Analyst Master Tracker", layout="wide")

st.title("📊 Analyst Master Tracker")

# --- 1. LOAD & SETUP DATA ---
# --- 1. LOAD & SETUP DATA ---
def load_data():
    if not os.path.exists(CSV_FILE):
        # The Master Schema
        df = pd.DataFrame(columns=["Date", "Deadline", "Task", "Category", "Priority", "Notes", "Status"])
        df.to_csv(CSV_FILE, index=False)
        return df
    else:
        df = pd.read_csv(CSV_FILE)
        # --- THE FIX IS HERE ---
        # We must convert the 'Deadline' text strings into actual Date Objects
        if 'Deadline' in df.columns:
            df['Deadline'] = pd.to_datetime(df['Deadline'], errors='coerce').dt.date
        return df
df = load_data()
import requests # Make sure you ran 'pip install requests'

def send_telegram(token, chat_id, df):
    # Filter for pending tasks
    pending = df[df['Status'] != "Done"]
    if pending.empty:
        return "No pending tasks! Relax. 🌴"
    
    # Build the message
    msg = [f"🚀 *DAILY BRIEFING* ({date.today()})\n"]
    
    for _, row in pending.iterrows():
        # Icons for priority
        icon = "🔴" if row['Priority'] == "High" else "🟡" if row['Priority'] == "Medium" else "⚪"
        # Format: 🔴 Task Name (Due: 2026-01-30)
        line = f"{icon} *{row['Task']}*\n   📅 Due: {row['Deadline']}"
        msg.append(line)
    
    final_text = "\n".join(msg)
    
    # Send to Telegram API
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    params = {"chat_id": chat_id, "text": final_text, "parse_mode": "Markdown"}
    resp = requests.get(url, params=params)
    return "Message Sent!" if resp.status_code == 200 else f"Error: {resp.text}"
# --- 2. SIDEBAR: ADD NEW TASK ---
with st.sidebar:
    st.header("1️⃣ Add New Task")
    with st.form("new_task_form", clear_on_submit=True):
        task = st.text_input("Task Description")
        col1, col2 = st.columns(2)
        with col1:
            cat = st.selectbox("Category", ["Deep Work", "Meetings", "Admin", "Learning", "Personal"])
            prio = st.selectbox("Priority", ["High", "Medium", "Low"])
        with col2:
            # Default deadline is today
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
            st.sidebar.divider()
st.sidebar.header("📲 Mobile Sync")
tg_token = st.sidebar.text_input("Bot Token", type="password")
tg_chat = st.sidebar.text_input("Chat ID")

if st.sidebar.button("Send to Telegram"):
    if tg_token and tg_chat:
        result = send_telegram(tg_token, tg_chat, df)
        st.sidebar.success(result)
    else:
        st.sidebar.error("Missing keys!")

# --- 3. DASHBOARD TABS ---
tab1, tab2 = st.tabs(["📋 Manage Tasks", "📈 Analyst Dashboard"])

# --- TAB 1: WORKING WITH DATA ---
with tab1:
    st.subheader("Your Workspace")
    
    # Filter: Show only active tasks?
    show_all = st.checkbox("Show Completed Tasks", value=False)
    
    if not df.empty:
        # Filter logic
        if not show_all:
            display_df = df[df['Status'] != "Done"]
        else:
            display_df = df

        # DATA EDITOR: The Excel-like grid
        edited_df = st.data_editor(
            display_df,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["Pending", "In Progress", "Done"],
                    required=True
                ),
                "Priority": st.column_config.SelectboxColumn(
                    "Priority",
                    options=["High", "Medium", "Low"],
                    required=True
                ),
                "Category": st.column_config.SelectboxColumn(
                    options=["Deep Work", "Meetings", "Admin", "Learning", "Personal"]
                ),
                "Deadline": st.column_config.DateColumn(
                    "Deadline",
                    format="YYYY-MM-DD",
                    step=1
                ),
                "Notes": st.column_config.TextColumn(width="medium")
            },
            key="main_editor"
        )
        
        # SAVE BUTTON
        if st.button("💾 Save Changes", type="primary"):
            # If we filtered the view, we need to merge changes back to the original CSV carefully
            # For simplicity in this version, we rewrite the whole file based on the editor
            # (Note: In a complex app, we would merge by ID, but this works for a personal tool)
            if not show_all:
                # If we were hiding completed tasks, we need to make sure we don't lose them when saving
                # So we take the edited rows + the hidden 'Done' rows
                done_rows = df[df['Status'] == "Done"]
                final_save = pd.concat([edited_df, done_rows], ignore_index=True)
            else:
                final_save = edited_df
            
            final_save.to_csv(CSV_FILE, index=False)
            st.success("Tracker Updated Successfully!")
            st.rerun()

    else:
        st.info("No tasks yet! Add one from the sidebar.")

# --- TAB 2: ANALYTICS ---
with tab2:
    st.subheader("Productivity Analytics")
    if not df.empty:
        col1, col2, col3 = st.columns(3)
        
        # KPI 1: Completion Rate
        total = len(df)
        done = len(df[df['Status'] == "Done"])
        pending = total - done
        col1.metric("Total Tasks", total)
        col2.metric("Completed", done)
        col3.metric("Pending", pending)
        
        st.divider()
        
        # Charts
        c1, c2 = st.columns(2)
        
        with c1:
            st.caption("Tasks by Priority")
            # Simple bar chart of counts
            st.bar_chart(df['Priority'].value_counts())
            
        with c2:
            st.caption("Tasks by Category")
            st.bar_chart(df['Category'].value_counts())
            
        # Advanced: High Priority Pending Table
        st.write("⚠️ **High Priority Pending Items**")
        high_prio = df[(df['Priority'] == "High") & (df['Status'] != "Done")]
        if not high_prio.empty:
            st.dataframe(high_prio[['Deadline', 'Task', 'Notes']], hide_index=True)
        else:
            st.success("No high priority tasks pending! Great job.")