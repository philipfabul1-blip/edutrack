"""All reading/writing of the .txt files lives here, so every feature shares
one consistent 8-field student format:
section,name,lrn,grade,adviser,parent_name,parent_contact,student_contact
"""
import os
import datetime
import config

FIELDS = ["section", "name", "lrn", "grade", "adviser",
          "parent_name", "parent_contact", "student_contact"]


def clean(text):
    """Commas would break the file format."""
    return text.replace(",", " ").strip()


def _lines(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [ln.strip() for ln in f if ln.strip()]


# ---------------- students ----------------
def load_students():
    students = []
    for gender, path in (("male", config.GENDER_M_FILE),
                         ("female", config.GENDER_F_FILE)):
        for line in _lines(path):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 8:
                rec = dict(zip(FIELDS, parts[:8]))
                rec["gender"] = gender
                students.append(rec)
    return students


def save_students(students):
    for gender, path in (("male", config.GENDER_M_FILE),
                         ("female", config.GENDER_F_FILE)):
        rows = sorted((s for s in students if s["gender"] == gender),
                      key=lambda s: (s["section"].lower(), s["name"].lower()))
        with open(path, "w", encoding="utf-8") as f:
            for s in rows:
                f.write(",".join(s[k] for k in FIELDS) + "\n")


def find_student_by_name(name):
    name = name.strip().lower()
    for s in load_students():
        if s["name"].lower() == name:
            return s
    return None


def find_student_by_lrn(lrn):
    for s in load_students():
        if s["lrn"] == lrn:
            return s
    return None


def students_in_section(section):
    return [s for s in load_students()
            if s["section"].lower() == section.strip().lower()]


def add_student(record):
    """record: dict with FIELDS + 'gender'. Returns (ok, message)."""
    students = load_students()
    if any(s["lrn"] == record["lrn"] for s in students):
        return False, "A student with that LRN already exists."
    students.append(record)
    save_students(students)
    add_section(record["section"])
    return True, "Saved!"


def delete_student(name):
    name = name.strip().lower()
    students = load_students()
    removed = [s for s in students if s["name"].lower() == name]
    save_students([s for s in students if s["name"].lower() != name])
    return removed


# ---------------- sections ----------------
def load_sections():
    secs = []
    for line in _lines(config.SECTION_FILE):
        name = line.split(",")[0].strip()
        if name and name.lower() not in [s.lower() for s in secs]:
            secs.append(name)
    for s in load_students():
        if s["section"].lower() not in [x.lower() for x in secs]:
            secs.append(s["section"])
    return sorted(secs, key=str.lower)


def save_sections(sections):
    with open(config.SECTION_FILE, "w", encoding="utf-8") as f:
        for s in sections:
            f.write(s + "\n")


def add_section(name):
    secs = load_sections()
    if name.lower() not in [s.lower() for s in secs]:
        secs.append(name)
        save_sections(secs)


def delete_section(name, delete_students=False):
    secs = [s for s in load_sections() if s.lower() != name.strip().lower()]
    save_sections(secs)
    removed = []
    if delete_students:
        students = load_students()
        removed = [s for s in students if s["section"].lower() == name.strip().lower()]
        save_students([s for s in students if s not in removed])
    return removed


# ---------------- attendance log ----------------
def start_session(section):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(config.ATTENDANCE_LOG, "a", encoding="utf-8") as f:
        f.write(f"\n=== Attendance Session: {section} | Date/Time: {now} ===\n")


def log_attendance(student, status="Present"):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(config.ATTENDANCE_LOG, "a", encoding="utf-8") as f:
        f.write(f"Section: {student['section']}, Name: {student['name']}, "
                f"LRN: {student['lrn']}, Status: {status}, Time: {now}\n")
    return now


def already_present_today(lrn):
    today = datetime.date.today().isoformat()
    for line in _lines(config.ATTENDANCE_LOG):
        if f"LRN: {lrn}," in line and "Status: Present" in line and f"Time: {today}" in line:
            return True
    return False
