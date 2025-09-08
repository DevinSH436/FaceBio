import os
import cv2
import numpy as np
import pandas as pd
import face_recognition
import datetime

STUDENT_CSV = "students.csv"
TEACHER_CSV = "teachers.csv"
ATTENDANCE_DIR = "attendance"

os.makedirs(ATTENDANCE_DIR, exist_ok=True)

for file, cols in [(STUDENT_CSV, ["Name", "Roll Number", "Batch", "Face Encoding"]),
                   (TEACHER_CSV, ["Name", "Roll Number", "Password"])]:
    if not os.path.exists(file):
        pd.DataFrame(columns=cols).to_csv(file, index=False)

def encode_face_from_image(image):
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    encodings = face_recognition.face_encodings(rgb_image)
    return encodings[0] if encodings else None

def capture_face_encoding_from_video():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 680)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)  

    encoding = None

    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        encoding = encode_face_from_image(frame)
        cv2.imshow("Capturing... Press Q to quit", frame)
        if encoding is not None:
            break
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    return encoding

def register_student(name, roll_no, batch):
    encoding = capture_face_encoding_from_video()
    if encoding is None:
        return False, "No face captured from video."

    encoding_str = ",".join(map(str, encoding))
    df = pd.read_csv(STUDENT_CSV)
    if roll_no in df["Roll Number"].astype(str).values:
        return False, "Student already registered."

    new_entry = pd.DataFrame([[name, roll_no, batch, encoding_str]], columns=df.columns)
    df = pd.concat([df, new_entry], ignore_index=True)
    df.to_csv(STUDENT_CSV, index=False)
    return True, "Student registered successfully."

def register_teacher(name, roll_no, password):
    df = pd.read_csv(TEACHER_CSV)
    if roll_no in df["Roll Number"].astype(str).values:
        return False, "Teacher already registered."
    new_entry = pd.DataFrame([[name, roll_no, password]], columns=df.columns)
    df = pd.concat([df, new_entry], ignore_index=True)
    df.to_csv(TEACHER_CSV, index=False)
    return True, "Teacher registered successfully."

def login_teacher(roll_no, password):
    df = pd.read_csv(TEACHER_CSV)
    record = df[df["Roll Number"].astype(str) == str(roll_no)]
    if not record.empty and record.iloc[0]["Password"] == password:
        return True, record.iloc[0]["Name"]
    return False, None

def take_attendance(batch, date_str):
    student_df = pd.read_csv(STUDENT_CSV)
    batch_students = student_df[student_df["Batch"] == batch]

    if batch_students.empty:
        return [], [], [], "No students found in this batch."

    known_encodings = []
    known_rolls = []
    known_names = []

    for _, row in batch_students.iterrows():
        encoding = np.array(row["Face Encoding"].split(","), dtype=np.float64)
        known_encodings.append(encoding)
        known_rolls.append(str(row["Roll Number"]))
        known_names.append(row["Name"])

    all_students_df = pd.read_csv(STUDENT_CSV)
    all_encodings = []
    all_rolls = []
    all_names = []

    for _, row in all_students_df.iterrows():
        encoding = np.array(row["Face Encoding"].split(","), dtype=np.float64)
        all_encodings.append(encoding)
        all_rolls.append(str(row["Roll Number"]))
        all_names.append(row["Name"])

    present = set()
    unauthorized = set()

    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_image)
        encodings = face_recognition.face_encodings(rgb_image, face_locations)

        for face_encoding, (top, right, bottom, left) in zip(encodings, face_locations):
            name = "Unauthorized"
            color = (0, 0, 255)

            matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
            if True in matches:
                best_index = np.argmin(face_recognition.face_distance(known_encodings, face_encoding))
                roll = known_rolls[best_index]
                name = known_names[best_index]
                color = (0, 255, 0)
                present.add(roll)
            else:
                matches_all = face_recognition.compare_faces(all_encodings, face_encoding, tolerance=0.5)
                if True in matches_all:
                    best_index = np.argmin(face_recognition.face_distance(all_encodings, face_encoding))
                    unauthorized_roll = all_rolls[best_index]
                    unauthorized.add(unauthorized_roll)

            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

        cv2.imshow("Taking Attendance... Press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    attendance_path = os.path.join(ATTENDANCE_DIR, f"{batch}_{date_str}.csv")
    attendance_data = []
    present_list = []
    absent_list = []

    for _, row in batch_students.iterrows():
        roll = str(row["Roll Number"])
        name = row["Name"]
        status = "Present" if roll in present else "Absent"
        attendance_data.append([name, roll, status])
        if status == "Present":
            present_list.append({"Name": name, "Roll Number": roll})
        else:
            absent_list.append({"Name": name, "Roll Number": roll})

    pd.DataFrame(attendance_data, columns=["Name", "Roll Number", "Status"]).to_csv(attendance_path, index=False)

    unauthorized_students = []
    for roll in unauthorized:
        if roll not in known_rolls:
            student = all_students_df[all_students_df["Roll Number"].astype(str) == roll]
            if not student.empty:
                unauthorized_students.append({
                    "Name": student.iloc[0]["Name"],
                    "Roll Number": roll
                })

    return present_list, absent_list, unauthorized_students, f"{batch}_{date_str}.csv"


def update_attendance(batch, date_str, updated_records):
    path = os.path.join(ATTENDANCE_DIR, f"{batch}_{date_str}.csv")
    pd.DataFrame(updated_records, columns=["Name", "Roll Number", "Status"]).to_csv(path, index=False)

def get_attendance_percentage(batch):
    student_df = pd.read_csv(STUDENT_CSV)
    batch_students = student_df[student_df["Batch"] == batch]
    if batch_students.empty:
        return []

    attendance_files = [f for f in os.listdir(ATTENDANCE_DIR) if f.startswith(batch + "_") and f.endswith(".csv")]

    
    attendance_count = {
        str(row["Roll Number"]): {"Name": row["Name"], "Present": 0, "Total": 0}
        for _, row in batch_students.iterrows()
    }

    for file in attendance_files:
        df = pd.read_csv(os.path.join(ATTENDANCE_DIR, file))
        for _, row in df.iterrows():
            roll = str(row["Roll Number"])
            if roll in attendance_count:
                attendance_count[roll]["Total"] += 1
                if row["Status"] == "Present":
                    attendance_count[roll]["Present"] += 1

    result = []
    for roll, data in attendance_count.items():
        total = data["Total"]
        percent = round(100 * data["Present"] / total, 2) if total > 0 else 0.0
        result.append({
            "Name": data["Name"],
            "Roll Number": roll,
            "Attendance %": percent
        })

    return result

def get_attendance_dates(batch):
    return sorted([f.replace(f"{batch}_", "").replace(".csv", "") for f in os.listdir(ATTENDANCE_DIR) if f.startswith(batch + "_")])

def get_students_below_attendance(batch, threshold):
    all_data = get_attendance_percentage(batch)
    return [x for x in all_data if x["Attendance %"] < threshold]

def get_student_attendance_history(roll):
    all_files = [f for f in os.listdir(ATTENDANCE_DIR) if f.endswith(".csv")]
    records = []

    for file in all_files:
        try:
            df = pd.read_csv(os.path.join(ATTENDANCE_DIR, file))
            df = df.dropna(subset=["Roll Number", "Status"])
            df["Roll Number"] = df["Roll Number"].astype(str).str.split(".").str[0]

            matched = df[df["Roll Number"] == str(roll)]
            if not matched.empty:
                status = matched.iloc[0]["Status"]
                date = file.replace(".csv", "").split("_")[-1]
                records.append({"Date": date, "Status": status})
        except Exception as e:
            continue

    return pd.DataFrame(records).sort_values(by="Date")


def get_all_students_below_threshold(threshold):
    all_files = [f for f in os.listdir("attendance") if f.endswith(".csv")]
    student_stats = {}

    for file in all_files:
        df = pd.read_csv(os.path.join("attendance", file))
        df = df.dropna(subset=["Roll Number", "Name", "Status"]) 
        for _, row in df.iterrows():
            try:
                roll = str(row["Roll Number"]).split(".")[0].strip()
                name = str(row["Name"]).strip()
                status = str(row["Status"]).strip().lower()
            except Exception:
                continue

            if roll not in student_stats:
                student_stats[roll] = {"Name": name, "Total": 0, "Present": 0}

            student_stats[roll]["Total"] += 1
            if status == "present":
                student_stats[roll]["Present"] += 1

    
    students_below = []
    for roll, stats in student_stats.items():
        total = stats["Total"]
        percent = (stats["Present"] / total) * 100 if total > 0 else 0
        if percent < threshold:
            students_below.append({
                "Roll Number": roll,
                "Name": stats["Name"],
                "Attendance %": round(percent, 2)
            })

    return pd.DataFrame(students_below)
