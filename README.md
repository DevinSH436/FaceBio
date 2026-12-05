<div align="center">

# FaceBio

**Face-recognition attendance system with a conversational AI layer.**

A webcam marks a batch present or absent from 128-d dlib face embeddings, flags registered students from other batches, and a local LLM agent (LangChain + Ollama) answers plain-English questions about the attendance records.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-webcam-5C3EE8?logo=opencv&logoColor=white)
![dlib](https://img.shields.io/badge/dlib-face__recognition-008000)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-agent-1C3C3C?logo=langchain&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-llama3-000000?logo=ollama&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-data-150458?logo=pandas&logoColor=white)

<img src="ProjectScreenshots/facescan.png" alt="Live recognition: a registered face boxed in green and labelled with the student's name" width="560">

</div>

---

## Overview

FaceBio replaces the paper roll call with a camera. A teacher logs in to a Streamlit dashboard, registers each student once by capturing a face encoding from the webcam, and then takes attendance for a batch by opening a live recognition window. Every face in the frame is compared against the batch's stored encodings; matches are drawn in green and marked **Present**, everyone else in the batch is marked **Absent**, and registered students who belong to a *different* batch are reported as unauthorized.

Each session is saved as a CSV per batch and date, which feeds the batch summaries, per-student history charts, a minimum-attendance checker, and a chatbot that turns questions such as *"What is the attendance percentage of student A from batch B5?"* into Pandas queries run by a local Llama 3 model.

## Features

| Area | What it does |
|---|---|
| **Teacher accounts** | Register and log in with a roll number and password (stored in `teachers.csv`). All other pages sit behind the login. |
| **Student registration** | Captures frames from the webcam until a face is found, then stores the 128-d encoding with name, roll number and batch in `students.csv`. Duplicate roll numbers are rejected. |
| **Real-time attendance** | Detects every face in each frame, matches it to the batch (`compare_faces`, tolerance 0.5, nearest by `face_distance`) and draws a labelled box: green for a match, red for anyone not in the batch. Press `Q` to finish. |
| **Out-of-batch detection** | Faces that are not in the selected batch but match another registered student are listed as unauthorized, with name and roll number. |
| **Review before saving** | Results open in an editable table so the teacher can correct statuses before finalizing the CSV. |
| **Batch summary** | Attendance percentage for every student in a batch, plus an editor for any past session of that batch. |
| **Student history** | Date-by-date status for a roll number with an attendance-over-time line chart. |
| **Minimum attendance** | Slider (default 75%) that lists every student below the threshold across all records. |
| **Attendance chatbot** | A LangChain Pandas DataFrame agent over all attendance CSVs (with a `Date` column added), backed by `llama3` running locally in Ollama. |

## Screenshots

<img src="ProjectScreenshots/Screenshot%202025-08-29%20213139.png" alt="Sidebar navigation: registration, live attendance, batch summary, student history, minimum-attendance checker and chatbot" width="220">

## Architecture

```mermaid
flowchart LR
    T(["Teacher"]) --> UI["Streamlit UI<br/>app.py"]

    subgraph BE["backend.py"]
        REG["register_student"]
        TAKE["take_attendance"]
        STATS["summaries, history,<br/>threshold checks"]
    end

    subgraph CV["Recognition loop"]
        CAM["Webcam frame<br/>OpenCV"] --> DET["face_locations"]
        DET --> ENC["face_encodings<br/>128-d dlib embedding"]
        ENC --> MATCH{"Match in batch?<br/>tolerance 0.5"}
        MATCH -- yes --> PRES["Present"]
        MATCH -- no --> OTHER{"Match in<br/>another batch?"}
        OTHER -- yes --> UNAUTH["Unauthorized"]
    end

    UI --> REG
    UI --> TAKE
    UI --> STATS
    UI --> BOT["chatbot_agent.py"]

    REG --> CAM
    TAKE --> CAM
    REG --> SCSV[("students.csv")]
    SCSV --> MATCH
    PRES --> ACSV[("attendance/<br/>batch_date.csv")]
    TAKE --> ACSV
    ACSV --> STATS
    ACSV --> BOT
    BOT --> AGENT["LangChain Pandas<br/>DataFrame agent"]
    AGENT --> LLM["Ollama llama3"]
```

**Data flow in short**

1. `register_student` grabs webcam frames until `face_recognition` returns an encoding, then appends it (comma-joined floats) to `students.csv`.
2. `take_attendance` loads encodings for the chosen batch and for all students, runs the recognition loop until `Q` is pressed, and writes `attendance/<batch>_<YYYY-MM-DD>.csv` with a `Present` or `Absent` row per batch member.
3. Summary, history and threshold pages aggregate those CSV files with Pandas.
4. `run_chatbot_query` concatenates every attendance CSV into one DataFrame and lets a zero-shot ReAct agent answer the question with the local `llama3` model.

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Face detection and embeddings | `face_recognition` (dlib) |
| Camera and drawing | OpenCV (`cv2.VideoCapture`, `cv2.imshow`) |
| UI | Streamlit (`st.data_editor`, `st.line_chart`, sidebar navigation) |
| Data | Pandas, NumPy, CSV files |
| Conversational layer | LangChain (`create_pandas_dataframe_agent` from `langchain_experimental`) |
| LLM runtime | Ollama, model `llama3` (runs locally) |

## Project Structure

```
FaceBio/
├── app.py                 # Streamlit app: login, registration, attendance, reports, chatbot pages
├── backend.py             # Face capture/recognition, CSV storage, attendance statistics
├── chatbot_agent.py       # LangChain Pandas agent over all attendance CSVs, backed by Ollama
├── ProjectScreenshots/    # UI and live-recognition screenshots
└── README.md

# Created at runtime (not committed)
├── students.csv           # Name, Roll Number, Batch, Face Encoding
├── teachers.csv           # Name, Roll Number, Password
└── attendance/            # <batch>_<YYYY-MM-DD>.csv, one per session
```

## Getting Started

### Prerequisites

- Python 3.10+ and a webcam. The recognition window uses `cv2.imshow`, so run the app on a desktop machine, not a headless server.
- `dlib` (pulled in by `face_recognition`) compiles from source on many systems: install **CMake** and a C++ compiler first (on Windows, the Visual Studio C++ Build Tools).
- [Ollama](https://ollama.com) for the chatbot page.

### Install and run

```bash
git clone https://github.com/DevinSH436/FaceBio.git
cd FaceBio

python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate

pip install cmake dlib face_recognition opencv-python streamlit pandas numpy
pip install "langchain<1.0" langchain-community langchain-experimental

ollama pull llama3          # only needed for the chatbot page

streamlit run app.py
```

> The code imports `langchain.llms` and `langchain.agents.agent`, which were removed in LangChain 1.0, hence the `<1.0` pin. Run the app from the repository root: the CSV files and `attendance/` folder are created relative to the working directory.

### First run

1. On the login page, choose **Register a New Teacher**, create an account, then log in.
2. **Register Student**: enter name, roll number and batch, then click *Capture & Register* and look at the camera.
3. **Take Attendance**: enter the batch and date, click *Start Attendance*, press `Q` in the camera window when done, review the table and click *Finalize Attendance*.
4. Explore **Batch Summary**, **Student History**, **Minimum Attendance** and **Chatbot??**.

## Roadmap

- Hash teacher passwords (for example with `bcrypt`) instead of storing them in plain text.
- Add a `requirements.txt` with pinned versions and migrate to `langchain_ollama` / current LangChain imports.
- Replace the open-ended Pandas agent (`allow_dangerous_code=True`) with a fixed set of attendance tools so the LLM never executes arbitrary Python.
- Move from CSV files to SQLite and record a timestamp and confidence score per recognition.

## Author

**Devin Shiv** — M.Sc. Computer Science (AI/ML)
GitHub: [@DevinSH436](https://github.com/DevinSH436)
