import csv
import os
import time
from datetime import datetime
import serial
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

SERIAL_PORT = "COM3"  
BAUD_RATE = 115200

USERS_FILE = "users.csv"
ATTENDANCE_FILE = "attendance.csv"
EXCEL_FILE = "attendance.xlsx"
COOLDOWN_SECONDS = 5  # Prevents accidental bounce scans on the same tap

USERS_HEADER = ["Card_UID", "User_ID", "Name"]
ATTENDANCE_HEADER = ["Date", "Time", "User_ID", "Name", "Card_UID", "Action"]


def write_header_file(filepath, header):
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)


def sync_excel_view(csv_path=ATTENDANCE_FILE, xlsx_path=EXCEL_FILE):
    """Writes an auto-fitted Excel workbook from attendance.csv so dates don't show ###."""
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance"

        with open(csv_path, mode="r", newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                ws.append(row)

        for col_idx, col_cells in enumerate(ws.columns, start=1):
            max_len = 0
            for cell in col_cells:
                val_str = str(cell.value or "")
                if len(val_str) > max_len:
                    max_len = len(val_str)
            ws.column_dimensions[get_column_letter(col_idx)].width = max(max_len + 4, 14)

        wb.save(xlsx_path)
    except PermissionError:
        print(f'NOTE: Close "{xlsx_path}" in Excel so the formatted sheet can update.')


def init_files():
    if not os.path.exists(USERS_FILE):
        write_header_file(USERS_FILE, USERS_HEADER)

    if not os.path.exists(ATTENDANCE_FILE):
        write_header_file(ATTENDANCE_FILE, ATTENDANCE_HEADER)
    else:
        with open(ATTENDANCE_FILE, mode="r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))

        if not rows:
            write_header_file(ATTENDANCE_FILE, ATTENDANCE_HEADER)
        elif rows[0] != ATTENDANCE_HEADER:
            backup_path = ATTENDANCE_FILE + ".bak"
            os.replace(ATTENDANCE_FILE, backup_path)
            write_header_file(ATTENDANCE_FILE, ATTENDANCE_HEADER)
            print(
                f"[INFO] Old '{ATTENDANCE_FILE}' backed up to '{backup_path}'. "
                f"Created new header: {', '.join(ATTENDANCE_HEADER)}"
            )

    sync_excel_view()


def load_users():
    users = {}
    with open(USERS_FILE, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            uid = row.get("Card_UID", "").strip().upper()
            if uid:
                users[uid] = (
                    row.get("User_ID", "N/A").strip(),
                    row.get("Name", "Unknown").strip(),
                )
    return users


def find_existing_user_by_id(user_id, users):
    """Returns (existing_uid, existing_name) if user_id is already enrolled, else None."""
    target = user_id.strip().upper()
    if not target or target == "N/A":
        return None
    for uid, (uid_val, name_val) in users.items():
        if uid_val.strip().upper() == target:
            return uid, name_val
    return None


def append_user_to_csv(uid, user_id, name):
    try:
        with open(USERS_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([uid, user_id, name])
        return True
    except PermissionError:
        print(f'ERROR: Close "{USERS_FILE}" in Excel first so enrollment can save.')
        return False


def get_next_action(uid):
    """Returns 'SIGNED IN' or 'SIGNED OUT' based on the user's last recorded action."""
    if not os.path.exists(ATTENDANCE_FILE):
        return "SIGNED IN"

    try:
        with open(ATTENDANCE_FILE, mode="r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    except PermissionError:
        print(f'ERROR: Close "{ATTENDANCE_FILE}" in Excel first.')
        return "SIGNED IN"

    last_action = None
    for row in rows[1:]:
        if len(row) >= 6 and row[4].strip().upper() == uid:
            last_action = row[5].strip().upper()

    if last_action == "SIGNED IN":
        return "SIGNED OUT"
    return "SIGNED IN"


def log_attendance(uid, user_id, name):
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    action = get_next_action(uid)

    try:
        with open(ATTENDANCE_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([date_str, time_str, user_id, name, uid, action])
    except PermissionError:
        print(f'ERROR: Close "{ATTENDANCE_FILE}" in Excel first so attendance can save.')
        return False

    sync_excel_view()
    print(
        f"[{action}] Name: {name} ({user_id}) | UID: {uid} | "
        f"Date: {date_str} | Time: {time_str}"
    )
    return True


def prompt_enrollment(uid, users):
    choice = input("Enroll this card now? (y/n): ").strip().lower()
    if choice != "y":
        print("Enrollment declined. Returning to card scan mode...")
        return None

    while True:
        user_id = input("Enter Student/Employee ID (or 'cancel' to abort): ").strip()
        if user_id.lower() == "cancel":
            print("Enrollment cancelled. Returning to card scan mode...")
            return None

        if not user_id:
            user_id = "N/A"

        conflict = find_existing_user_by_id(user_id, users)
        if conflict is not None:
            existing_uid, existing_name = conflict
            print(
                f"[FLAG - ID MISMATCH / ALREADY ENROLLED] ID '{user_id}' is already "
                f"assigned to {existing_name} (Card UID: {existing_uid}), which does "
                f"not match scanned card UID {uid}."
            )
            retry = input("Enter a different ID number? (y/n): ").strip().lower()
            if retry != "y":
                print("Enrollment cancelled due to ID conflict. Returning to scan mode...")
                return None
            continue

        break

    name = input("Enter Full Name: ").strip()
    if not name:
        print("Name cannot be empty. Enrollment cancelled. Returning to scan mode...")
        return None

    if not append_user_to_csv(uid, user_id, name):
        return None

    users[uid] = (user_id, name)
    print(f"Enrolled {name} (ID: {user_id}) -> Card UID: {uid}")
    return (user_id, name)


def send_feedback(ser, cmd):
    ser.write((cmd + "\n").encode("utf-8"))
    ser.flush()


def flush_serial_input(ser):
    while ser.in_waiting > 0:
        ser.readline()


def main():
    init_files()
    users = load_users()
    last_seen = {}

    print(f"Using attendance CSV: {os.path.abspath(ATTENDANCE_FILE)}")
    print(f"Using formatted Excel view: {os.path.abspath(EXCEL_FILE)}")
    print(f"Opening {SERIAL_PORT} at {BAUD_RATE} baud...")
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("Ready. Tap an RFID card to sign in or sign out.")

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line.startswith("UID:"):
                continue

            uid = " ".join(line[4:].upper().split())
            if not uid:
                continue

            now_ts = time.time()
            if uid in last_seen and (now_ts - last_seen[uid]) < COOLDOWN_SECONDS:
                continue
            last_seen[uid] = now_ts

            if uid in users:
                user_id, name = users[uid]
                if log_attendance(uid, user_id, name):
                    send_feedback(ser, "ALLOW")
                else:
                    send_feedback(ser, "DENY")
            else:
                now = datetime.now()
                print(
                    f"[DECLINED - UNENROLLED] UID: {uid} | "
                    f"Date: {now.strftime('%Y-%m-%d')} | Time: {now.strftime('%H:%M:%S')}"
                )
                send_feedback(ser, "DENY")

                enrolled = prompt_enrollment(uid, users)
                flush_serial_input(ser)

                if enrolled:
                    user_id, name = enrolled
                    if log_attendance(uid, user_id, name):
                        send_feedback(ser, "ALLOW")
                else:
                    print("Scanning for cards...")


if __name__ == "__main__":
    main()