"""Live attendance session: camera -> face match -> student record -> log."""
import cv2
import config
import storage
import faces

WINDOW = "EduTrack - Attendance (press Q to finish)"


def run_attendance(cam):
    sections = storage.load_sections()
    if not sections:
        print("No sections yet. Register a student first.")
        return
    print("Sections:", ", ".join(sections))
    section = input("Section to take attendance for: ").strip()
    roster = storage.students_in_section(section)
    if not roster:
        print(f"❌ No students found in section '{section}'.")
        return
    section = roster[0]["section"]

    known = faces.load_encodings()
    by_lrn = {s["lrn"]: s for s in roster}
    missing = [s["name"] for s in roster if s["lrn"] not in known]
    if missing:
        print("⚠️ No face enrolled for:", ", ".join(missing))
    if not any(l in known for l in by_lrn):
        print("❌ Nobody in this section has an enrolled face. Use 'Enroll face' first.")
        return

    storage.start_session(section)
    present = {l for l in by_lrn if storage.already_present_today(l)}
    last = []
    n = 0
    print(f"✅ Session started for {section}. Press Q in the video window to finish.")

    while True:
        frame = cam.read()
        if frame is None:
            if cv2.waitKey(30) & 0xFF == ord("q"):
                break
            continue
        n += 1
        if n % config.PROCESS_EVERY_N_FRAMES == 0:
            last = faces.recognize(frame, known)

        for lrn, (top, right, bottom, left) in last:
            if lrn in by_lrn:
                st = by_lrn[lrn]
                if lrn not in present:
                    present.add(lrn)
                    when = storage.log_attendance(st, "Present")
                    print(f"✅ Present: {st['name']} ({st['section']}) at {when}")
                color, label = (0, 200, 0), f"{st['name']} - Present"
            elif lrn is not None:
                color, label = (0, 165, 255), "Other section"
            else:
                color, label = (0, 0, 255), "Unknown"
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, label, (left, max(top - 8, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        cv2.putText(frame, f"{section}: {len(present)}/{len(roster)} present",
                    (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.imshow(WINDOW, frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cv2.destroyWindow(WINDOW)
    if config.MARK_ABSENT_ON_EXIT:
        for lrn, st in by_lrn.items():
            if lrn not in present:
                storage.log_attendance(st, "Absent")
    print(f"\nSession finished: {len(present)}/{len(roster)} present.")
    print(f"Log saved to {config.ATTENDANCE_LOG}")
