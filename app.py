import streamlit as st
import pandas as pd
import datetime
import backend
import os
from chatbot_agent import run_chatbot_query

st.set_page_config(page_title="Facial Attendance", layout="centered")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "teacher_name" not in st.session_state:
    st.session_state.teacher_name = ""

def login_page():
    st.title("Teacher Login")
    if st.button("Register a New Teacher"):
        st.session_state.page = "register_teacher"
    roll = st.text_input("Roll Number")
    pwd = st.text_input("Password", type="password")
    if st.button("Login"):
        success, name = backend.login_teacher(roll, pwd)
        if success:
            st.session_state.logged_in = True
            st.session_state.teacher_name = name
            st.success(f"Welcome, {name}!")
        else:
            st.error("Login failed.")

def register_teacher_page():
    st.title("Register Teacher")
    name = st.text_input("Name")
    roll = st.text_input("Roll Number")
    pwd = st.text_input("Password", type="password")
    if st.button("Register"):
        ok, msg = backend.register_teacher(name, roll, pwd)
        st.success(msg) if ok else st.error(msg)
    if st.button("Back to Login"):
        st.session_state.page = "login"

def register_student_page():
    st.title("🎓 Register Student")
    name = st.text_input("Student Name")
    roll = st.text_input("Roll Number")
    batch = st.text_input("Batch")
    if st.button("Capture & Register"):
        ok, msg = backend.register_student(name, roll, batch)
        st.success(msg) if ok else st.error(msg)

def take_attendance_page():
    st.title("Take Attendance")
    batch = st.text_input("Enter Batch")
    date = st.date_input("Select Date", datetime.date.today())

    if st.button("Start Attendance"):
        if not batch:
            st.warning("Enter batch first.")
            return
        present, absent, unauthorized, msg = backend.take_attendance(batch, date.strftime("%Y-%m-%d"))
        st.session_state['present'] = present
        st.session_state['absent'] = absent
        st.session_state['batch'] = batch
        st.session_state['date_str'] = date.strftime("%Y-%m-%d")
        st.success(f"Attendance saved to {msg}")

    
        if unauthorized:
            for student in unauthorized:
                st.warning(f"⚠️ Unauthorized Student Detected: {student['Name']} (Roll: {student['Roll Number']})")


    if 'present' in st.session_state or 'absent' in st.session_state:
        st.subheader("Review Attendance")

        all_students = st.session_state['present'] + st.session_state['absent']
        df = pd.DataFrame(all_students)
        df["Status"] = df["Roll Number"].apply(lambda r: "Present" if r in [x["Roll Number"] for x in st.session_state['present']] else "Absent")
        edited_df = st.data_editor(df, num_rows="dynamic")

        if st.button("Finalize Attendance"):
            backend.update_attendance(st.session_state['batch'], st.session_state['date_str'], edited_df.to_dict(orient="records"))
            st.success("✅ Attendance finalized!")
            for key in ['present', 'absent', 'batch', 'date_str']:
                st.session_state.pop(key, None)

def batch_summary_page():
    st.title("Batch Attendance Summary")
    batch = st.text_input("Enter Batch Name")

    if st.button("Get Summary"):
        data = backend.get_attendance_percentage(batch)
        if data:
            df = pd.DataFrame(data)
            st.dataframe(df)
        else:
            st.warning("No attendance data found for this batch.")

    st.subheader("Edit Past Attendance")
    if batch:
        dates = backend.get_attendance_dates(batch)
        if dates:
            date_choice = st.selectbox("Select Date to Edit", dates)
            if date_choice:
                df = pd.read_csv(f"attendance/{batch}_{date_choice}.csv")
                edited = st.data_editor(df)
                if st.button("Save Changes"):
                    backend.update_attendance(batch, date_choice, edited.to_dict(orient="records"))
                    st.success("Updated successfully.")

def student_history_page():
    st.title("Student Attendance History")
    roll = st.text_input("Enter Roll Number")

    if st.button("View History"):
        df = backend.get_student_attendance_history(roll)
        if df is not None and not df.empty:
            st.dataframe(df)
            st.subheader("Attendance Over Time")
            df["Present"] = df["Status"].apply(lambda x: 1 if x == "Present" else 0)
            st.line_chart(df.set_index("Date")["Present"])
        else:
            st.warning("No history found for this student.")

def chatbot_page():
    st.title("Attendance Chatbot")
    prompt = st.text_area("Ask a question ('What is the attendance percentage of student A from B5?'):")
    if st.button("Ask"):
        if prompt.strip(): #Ts trolling bro i hate ts
            response = run_chatbot_query(prompt)
            st.success(response)
        else:
            st.warning("Please enter a question.")

def minimum_attendance_page():
    st.title("Minimum Attendance Checker")
    threshold = st.slider("Select Minimum Attendance %", 0, 100, 75)

    students_below = backend.get_all_students_below_threshold(threshold)

    if not students_below.empty:
        st.subheader(f"Students below {threshold}% attendance")
        st.dataframe(pd.DataFrame(students_below))
    else:
        st.success("✅ No students are below the threshold!")

if "page" not in st.session_state:
    st.session_state.page = "login"

if not st.session_state.logged_in:
    if st.session_state.page == "register_teacher":
        register_teacher_page()
    else:
        login_page()
else:
    st.sidebar.title("Navigation")
    option = st.sidebar.radio("Choose", [
        "Register Student",
        "Take Attendance",
        "Batch Summary",
        "Student History",
        "Minimum Attendance",
        "Chatbot??"
    ])
    st.sidebar.write(f"{st.session_state.teacher_name}")

    if option == "Register Student":
        register_student_page()
    elif option == "Take Attendance":
        take_attendance_page()
    elif option == "Batch Summary":
        batch_summary_page()
    elif option == "Student History":
        student_history_page()
    elif option == "Minimum Attendance":
        minimum_attendance_page()
    elif option == "Chatbot??":
        chatbot_page()
