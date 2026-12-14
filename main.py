"""EduTrack - run this file:  python main.py"""
import config
import storage

_cam = None


def get_camera():
    """Start the ESP32-S3 camera once, only when a feature needs it."""
    global _cam
    if _cam is None:
        from camera import Camera
        cam = Camera()
        if not cam.start():
            print("❌ No camera available. Check the ESP32 IP in config.py and Wi-Fi.")
            return None
        _cam = cam
    return _cam


def ask_int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        return -1


# ---------------- views / searches ----------------
def print_section(sec):
    students = storage.students_in_section(sec)
    print(f"\nsection: {sec}")
    for label, g in (("Male", "male"), ("Female", "female")):
        print(f" {label}:")
        rows = [s for s in students if s["gender"] == g]
        if not rows:
            print("  (None)")
        for s in rows:
            print(f"  {s['name']}")


def view_lists():
    secs = storage.load_sections()
    if not secs:
        print("(no sections yet)")
    for sec in secs:
        print_section(sec)
    print()


def search_section():
    q = input("Enter section to search: ").strip().lower()
    for sec in storage.load_sections():
        if sec.lower() == q:
            print_section(sec)
            return
    print(f"❌ Section '{q}' was not found.")


def search_student():
    s = storage.find_student_by_name(input("Enter student name to search: "))
    if not s:
        print("\n❌ Student was not found in the records.")
        return
    import os
    enrolled = os.path.isdir(os.path.join(config.FACES_DIR, s["lrn"]))
    print("\nStudent Found!")
    print(f" Name:            {s['name']}")
    print(f" Gender:          {s['gender'].title()}")
    print(f" Section:         {s['section']}")
    print(f" LRN:             {s['lrn']}")
    print(f" Grade Level:     {s['grade']}")
    print(f" Adviser:         {s['adviser']}")
    print(f" Parent's Name:   {s['parent_name']}")
    print(f" Parent Contact:  {s['parent_contact']}")
    print(f" Student Contact: {s['student_contact']}")
    print(f" Face enrolled:   {'Yes' if enrolled else 'No'}")


# ---------------- register / delete ----------------
def register_student():
    print("--- Student Registration ---")
    rec = {
        "lrn": storage.clean(input("Enter LRN: ")),
        "name": storage.clean(input("Enter student name: ")),
        "grade": storage.clean(input("Enter grade level: ")),
        "section": storage.clean(input("Enter Section: ")),
        "adviser": storage.clean(input("Enter adviser name: ")),
        "parent_name": storage.clean(input("Enter parent's name: ")),
        "parent_contact": storage.clean(input("Enter parent's contact number: ")),
        "student_contact": storage.clean(input("Enter student's contact number: ")),
    }
    if not rec["lrn"] or not rec["name"] or not rec["section"]:
        print("❌ LRN, name and section are required.")
        return
    gender = input("Enter gender (male/female): ").strip().lower()
    if gender not in ("male", "female"):
        print("❌ Only 'male' or 'female' can be saved to the gender files.")
        return
    rec["gender"] = gender
    ok, msg = storage.add_student(rec)
    print(("✅ " if ok else "❌ ") + msg)
    if ok and input("Enroll face now using the camera? (y/n): ").strip().lower() == "y":
        enroll_face(rec)


def enroll_face(student=None):
    if student is None:
        student = storage.find_student_by_name(input("Student name to enroll: "))
        if not student:
            print("❌ Student not found.")
            return
    cam = get_camera()
    if cam:
        import faces
        faces.enroll_student(student, cam)


def delete_menu():
    choice = ask_int("Choose: 1 - Delete A Section, 2 - Delete A Name: ")
    if choice == 1:
        name = input("Enter section to delete: ").strip()
        count = len(storage.students_in_section(name))
        delete_students = False
        if count:
            delete_students = input(f"{count} student(s) are in it. Delete them too? (y/n): ").strip().lower() == "y"
            if not delete_students:
                print("Cancelled (students would be left without a section).")
                return
        removed = storage.delete_section(name, delete_students)
        _remove_faces(removed)
        print("Deleted!")
    elif choice == 2:
        removed = storage.delete_student(input("Enter name to delete: "))
        _remove_faces(removed)
        print("Deleted!" if removed else "No student with that name.")


def _remove_faces(students):
    if students:
        import faces
        for s in students:
            faces.delete_face(s["lrn"])


# ---------------- attendance ----------------
def take_attendance():
    cam = get_camera()
    if cam:
        from attendance import run_attendance
        run_attendance(cam)


def test_camera():
    import cv2
    cam = get_camera()
    if not cam:
        return
    print("Showing live camera. Press Q to close.")
    while True:
        frame = cam.read()
        if frame is not None:
            cv2.imshow("Camera test", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cv2.destroyWindow("Camera test")


def main():
    actions = {
        1: ("View lists", view_lists),
        2: ("Register student (+ face)", register_student),
        3: ("Enroll / re-enroll a face", enroll_face),
        4: ("Search student", search_student),
        5: ("Search section", search_section),
        6: ("Delete section / student", delete_menu),
        7: ("TAKE ATTENDANCE (ESP32-S3 camera)", take_attendance),
        8: ("Test camera", test_camera),
        0: ("Exit", None),
    }
    try:
        while True:
            print("\n===== EduTrack =====")
            for k, (label, _) in actions.items():
                print(f" {k} - {label}")
            c = ask_int("Choose: ")
            if c == 0:
                break
            if c in actions:
                actions[c][1]()
            else:
                print("Invalid choice.")
    finally:
        if _cam:
            _cam.stop()


if __name__ == "__main__":
    main()
