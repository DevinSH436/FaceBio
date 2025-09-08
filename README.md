# FaceBio

Overview

This project is a full-stack attendance management system that uses facial recognition to automatically mark attendance.
It integrates computer vision (OpenCV + dlib + face_recognition) with a Streamlit-based user interface, while also adding an AI-powered chatbot (LangChain + Ollama) for querying attendance records.

The system can:

Detect and recognize student faces in real time using a webcam.

Mark students Present or Absent, and flag unauthorized students.

Store and manage attendance records in structured CSV files.

Provide batch summaries, student history tracking, and minimum attendance alerts.

Answer natural language questions like “What is the attendance percentage of student 22103150?” via the integrated chatbot.

# Features

Student & Teacher Registration – Face encoding stored in students.csv, teacher credentials stored in teachers.csv.

Real-Time Attendance – Live face recognition using CNN-based embeddings.

Unauthorized Detection – Detects students outside the registered batch.

Batch Attendance Summary – Shows attendance percentages for all students in a batch.

Student Attendance History – View attendance over time with trend visualization.

Minimum Attendance Checker – Identify students below a threshold (e.g., 75%).

Chatbot – Natural language queries on attendance data using LangChain + Ollama.

# Tech Stack

Python 3.10+

Libraries & Tools:

face_recognition → Facial recognition (built on dlib CNN model)

OpenCV → Webcam integration & face detection

Streamlit → Interactive user interface

Pandas & NumPy → Data handling & CSV management

LangChain + Ollama → AI-powered chatbot for attendance queries
