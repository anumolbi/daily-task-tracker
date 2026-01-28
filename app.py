import streamlit as st
import pandas as pd
import os
from datetime import date

# 1. SETUP: Define where we save the data
CSV_FILE = 'my_tasks.csv'

st.title("✅ My Daily Analyst Tracker")

# 2. LOAD DATA: Check if file exists, if not, create an empty one
if not os.path.exists(CSV_FILE):
    # Create an empty DataFrame with these columns
    df = pd.DataFrame(columns=["Date", "Task", "Status", "Category"])
    df.to_csv(CSV_FILE, index=False)
else:
    df = pd.read_csv(CSV_FILE)

# 3. SIDEBAR: Input new tasks
st.sidebar.header("Add New Task")
with st.sidebar.form("new_task_form"):
    task_name = st.text_input("What needs to be done?")
    category = st.selectbox("Category", ["Work", "Study", "Personal"])
    submitted = st.form_submit_button("Add Task")

    if submitted and task_name:
        # Create a new row of data
        new_entry = pd.DataFrame({
            "Date": [date.today()],
            "Task": [task_name],
            "Status": ["Pending"],
            "Category": [category]
        })
        # Append it to the CSV file
        new_entry.to_csv(CSV_FILE, mode='a', header=False, index=False)
        st.success("Task added!")
        st.rerun()

# 4. MAIN SCREEN: Show and Edit tasks
st.subheader("Today's To-Do List")

# This allows you to edit the table (like Excel) directly in the browser
edited_df = st.data_editor(
    df,
    num_rows="dynamic",
    column_config={
        "Status": st.column_config.SelectboxColumn(
            "Status",
            options=["Pending", "In Progress", "Done"],
            required=True
        )
    },
    key="task_editor"
)

# 5. SAVE BUTTON: Save changes made in the table above
if st.button("Save Changes to File"):
    edited_df.to_csv(CSV_FILE, index=False)
    st.success("Saved successfully!")

# 6. ANALYST CORNER: Simple Charts
st.divider()
st.subheader("📊 Analyst Corner")
if not df.empty:
    # Count how many tasks are in each category
    st.bar_chart(df['Category'].value_counts())