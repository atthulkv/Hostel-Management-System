"""
Hostel Management System (v2)
-------------------------------
Streamlit + SQLite project for managing hostel students, rooms, fees,
attendance, complaints, and visitor/outpass logs.

Run with:
    streamlit run hostel_app.py

Default admin login:
    username: admin
    password: admin123
"""

import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, datetime

DB_NAME = "hostel.db"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

# ===========================================================
# PAGE CONFIG + GLOBAL STYLE
# ===========================================================

st.set_page_config(page_title="Hostel Management System", page_icon="🏠", layout="wide")

st.markdown("""
<style>
    #MainMenu, footer {visibility: hidden;}

    .stApp {
        background: radial-gradient(circle at top left, #1b1f3b 0%, #0e1117 55%);
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1b1f3b 0%, #12142b 100%);
        border-right: 1px solid rgba(255,255,255,0.06);
    }

    .app-title {
        font-size: 26px;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 0px;
    }
    .app-subtitle {
        color: #9aa0c3;
        font-size: 13px;
        margin-top: -6px;
        margin-bottom: 18px;
    }

    .page-header {
        font-size: 32px;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 2px;
    }
    .page-sub {
        color: #9aa0c3;
        margin-bottom: 20px;
        font-size: 14px;
    }

    .metric-card {
        background: linear-gradient(135deg, rgba(124,92,255,0.18), rgba(124,92,255,0.05));
        border: 1px solid rgba(124,92,255,0.35);
        border-radius: 14px;
        padding: 18px 20px;
        text-align: left;
    }
    .metric-card h3 {
        margin: 0;
        font-size: 13px;
        font-weight: 600;
        color: #b9bce0;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-card p {
        margin: 6px 0 0 0;
        font-size: 28px;
        font-weight: 800;
        color: #ffffff;
    }

    .badge {
        display: inline-block;
        padding: 3px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
    }
    .badge-green { background: rgba(46, 204, 113, 0.18); color: #2ecc71; }
    .badge-red   { background: rgba(231, 76, 60, 0.18); color: #e74c3c; }
    .badge-amber { background: rgba(241, 196, 15, 0.18); color: #f1c40f; }
    .badge-blue  { background: rgba(52, 152, 219, 0.18); color: #3498db; }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# ===========================================================
# DATABASE SETUP
# ===========================================================

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_no TEXT PRIMARY KEY,
            capacity INTEGER NOT NULL,
            occupied INTEGER NOT NULL DEFAULT 0,
            room_type TEXT DEFAULT 'Non-AC',
            rent REAL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT UNIQUE NOT NULL,
            room_no TEXT,
            contact TEXT,
            admission_date TEXT,
            FOREIGN KEY (room_no) REFERENCES rooms(room_no)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            paid_date TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            att_date TEXT NOT NULL,
            status TEXT NOT NULL,
            UNIQUE(student_id, att_date),
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            raised_date TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS visitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            purpose TEXT NOT NULL,
            out_time TEXT NOT NULL,
            expected_return TEXT NOT NULL,
            actual_return TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


# ===========================================================
# ROOM FUNCTIONS
# ===========================================================

def add_room(room_no, capacity, room_type, rent):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO rooms (room_no, capacity, occupied, room_type, rent) VALUES (?, ?, 0, ?, ?)",
            (room_no, capacity, room_type, rent),
        )
        conn.commit()
        return True, "Room added successfully."
    except sqlite3.IntegrityError:
        return False, "Room number already exists."
    finally:
        conn.close()


def get_rooms_df():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM rooms ORDER BY room_no", conn)
    conn.close()
    return df


def get_available_rooms():
    conn = get_connection()
    rooms = conn.execute(
        "SELECT room_no FROM rooms WHERE occupied < capacity ORDER BY room_no"
    ).fetchall()
    conn.close()
    return [r[0] for r in rooms]


# ===========================================================
# STUDENT FUNCTIONS
# ===========================================================

def add_student(name, roll_no, room_no, contact, admission_date):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO students (name, roll_no, room_no, contact, admission_date)
               VALUES (?, ?, ?, ?, ?)""",
            (name, roll_no, room_no, contact, admission_date),
        )
        if room_no:
            conn.execute(
                "UPDATE rooms SET occupied = occupied + 1 WHERE room_no = ?",
                (room_no,),
            )
        conn.commit()
        return True, "Student added successfully."
    except sqlite3.IntegrityError:
        return False, "Roll number already exists."
    finally:
        conn.close()


def get_students_df(search_term=None):
    conn = get_connection()
    if search_term:
        like = f"%{search_term}%"
        df = pd.read_sql_query(
            """SELECT * FROM students
               WHERE name LIKE ? OR roll_no LIKE ? OR room_no LIKE ?
               ORDER BY id""",
            conn, params=(like, like, like),
        )
    else:
        df = pd.read_sql_query("SELECT * FROM students ORDER BY id", conn)
    conn.close()
    return df


def get_student_options():
    df = get_students_df()
    return {f"{row['name']} ({row['roll_no']})": row['id'] for _, row in df.iterrows()}


def delete_student(student_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT room_no FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    if row and row[0]:
        conn.execute(
            "UPDATE rooms SET occupied = MAX(occupied - 1, 0) WHERE room_no = ?",
            (row[0],),
        )
    conn.commit()
    conn.close()


# ===========================================================
# FEE FUNCTIONS  (logic: status auto-derived from due_date)
# ===========================================================

def add_fee_record(student_id, amount, due_date):
    conn = get_connection()
    conn.execute(
        """INSERT INTO fees (student_id, amount, due_date, paid_date, status)
           VALUES (?, ?, ?, NULL, 'Pending')""",
        (student_id, amount, due_date),
    )
    conn.commit()
    conn.close()


def mark_fee_paid(fee_id):
    conn = get_connection()
    conn.execute(
        "UPDATE fees SET status = 'Paid', paid_date = ? WHERE id = ?",
        (str(date.today()), fee_id),
    )
    conn.commit()
    conn.close()


def get_fees_df():
    """Returns fees with a computed effective status: Paid / Pending / Overdue."""
    conn = get_connection()
    df = pd.read_sql_query("""
        SELECT fees.id, students.name, students.roll_no, fees.amount,
               fees.due_date, fees.paid_date, fees.status
        FROM fees
        JOIN students ON fees.student_id = students.id
        ORDER BY fees.due_date DESC
    """, conn)
    conn.close()

    today_str = str(date.today())

    def effective_status(row):
        if row["status"] == "Paid":
            return "Paid"
        if row["due_date"] < today_str:
            return "Overdue"
        return "Pending"

    if not df.empty:
        df["effective_status"] = df.apply(effective_status, axis=1)
    else:
        df["effective_status"] = []
    return df


# ===========================================================
# ATTENDANCE FUNCTIONS  (logic: % attendance + at-risk flag)
# ===========================================================

def mark_attendance(student_id, att_date, status):
    conn = get_connection()
    conn.execute("""
        INSERT INTO attendance (student_id, att_date, status)
        VALUES (?, ?, ?)
        ON CONFLICT(student_id, att_date) DO UPDATE SET status = excluded.status
    """, (student_id, att_date, status))
    conn.commit()
    conn.close()


def get_attendance_summary():
    conn = get_connection()
    df = pd.read_sql_query("""
        SELECT students.id as student_id, students.name, students.roll_no,
               attendance.status
        FROM students
        LEFT JOIN attendance ON attendance.student_id = students.id
    """, conn)
    conn.close()

    if df.empty:
        return pd.DataFrame(columns=["Name", "Roll No", "Days Marked", "Present", "Attendance %", "Flag"])

    summary = []
    for (sid, name, roll), group in df.groupby(["student_id", "name", "roll_no"]):
        marked = group["status"].notna().sum()
        present = (group["status"] == "Present").sum()
        pct = round((present / marked) * 100, 1) if marked > 0 else 0.0
        flag = "⚠️ At Risk" if marked > 0 and pct < 75 else "✅ Good"
        summary.append([name, roll, int(marked), int(present), pct, flag])

    return pd.DataFrame(summary, columns=["Name", "Roll No", "Days Marked", "Present", "Attendance %", "Flag"])


# ===========================================================
# COMPLAINT FUNCTIONS  (logic: priority + status workflow)
# ===========================================================

def add_complaint(student_id, category, description, priority):
    conn = get_connection()
    conn.execute("""
        INSERT INTO complaints (student_id, category, description, priority, status, raised_date)
        VALUES (?, ?, ?, ?, 'Open', ?)
    """, (student_id, category, description, priority, str(date.today())))
    conn.commit()
    conn.close()


def update_complaint_status(complaint_id, new_status):
    conn = get_connection()
    conn.execute("UPDATE complaints SET status = ? WHERE id = ?", (new_status, complaint_id))
    conn.commit()
    conn.close()


def get_complaints_df():
    conn = get_connection()
    df = pd.read_sql_query("""
        SELECT complaints.id, students.name, students.roll_no, complaints.category,
               complaints.description, complaints.priority, complaints.status,
               complaints.raised_date
        FROM complaints
        JOIN students ON complaints.student_id = students.id
        ORDER BY
            CASE complaints.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            complaints.raised_date DESC
    """, conn)
    conn.close()
    return df


# ===========================================================
# VISITOR / OUTPASS FUNCTIONS  (logic: overdue return flag)
# ===========================================================

def add_visitor_log(student_id, purpose, out_time, expected_return):
    conn = get_connection()
    conn.execute("""
        INSERT INTO visitors (student_id, purpose, out_time, expected_return, actual_return)
        VALUES (?, ?, ?, ?, NULL)
    """, (student_id, purpose, out_time, expected_return))
    conn.commit()
    conn.close()


def mark_returned(visitor_id):
    conn = get_connection()
    conn.execute(
        "UPDATE visitors SET actual_return = ? WHERE id = ?",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), visitor_id),
    )
    conn.commit()
    conn.close()


def get_visitors_df():
    conn = get_connection()
    df = pd.read_sql_query("""
        SELECT visitors.id, students.name, students.roll_no, visitors.purpose,
               visitors.out_time, visitors.expected_return, visitors.actual_return
        FROM visitors
        JOIN students ON visitors.student_id = students.id
        ORDER BY visitors.id DESC
    """, conn)
    conn.close()

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    def status(row):
        if row["actual_return"]:
            return "Returned"
        if row["expected_return"] < now_str:
            return "⚠️ Overdue"
        return "Out"

    if not df.empty:
        df["status"] = df.apply(status, axis=1)
    else:
        df["status"] = []
    return df


# ===========================================================
# DASHBOARD STATS
# ===========================================================

def get_dashboard_stats():
    conn = get_connection()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_rooms = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
    total_capacity = conn.execute("SELECT COALESCE(SUM(capacity), 0) FROM rooms").fetchone()[0]
    total_occupied = conn.execute("SELECT COALESCE(SUM(occupied), 0) FROM rooms").fetchone()[0]
    open_complaints = conn.execute("SELECT COUNT(*) FROM complaints WHERE status != 'Resolved'").fetchone()[0]
    students_out = conn.execute("SELECT COUNT(*) FROM visitors WHERE actual_return IS NULL").fetchone()[0]
    conn.close()
    return {
        "total_students": total_students,
        "total_rooms": total_rooms,
        "total_capacity": total_capacity,
        "total_occupied": total_occupied,
        "open_complaints": open_complaints,
        "students_out": students_out,
    }


def metric_card(col, label, value):
    col.markdown(f"""
    <div class="metric-card">
        <h3>{label}</h3>
        <p>{value}</p>
    </div>
    """, unsafe_allow_html=True)


def badge(text, kind):
    return f'<span class="badge badge-{kind}">{text}</span>'


# ===========================================================
# LOGIN GATE
# ===========================================================

def login_screen():
    st.markdown('<div class="page-header">🏠 Hostel Management System</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Please sign in to continue</div>', unsafe_allow_html=True)

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In", use_container_width=True)
        if submitted:
            if username == ADMIN_USER and password == ADMIN_PASS:
                st.session_state["logged_in"] = True
                st.rerun()
            else:
                st.error("Invalid username or password.")

    st.caption("Default login — username: `admin`  ·  password: `admin123`")


# ===========================================================
# MAIN APP
# ===========================================================

init_db()

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    login_screen()
    st.stop()

# ---------------- SIDEBAR ----------------
st.sidebar.markdown('<div class="app-title">🏠 Hostel Manager</div>', unsafe_allow_html=True)
st.sidebar.markdown('<div class="app-subtitle">Admin Console</div>', unsafe_allow_html=True)

menu = st.sidebar.radio(
    "Navigate",
    [
        "📊 Dashboard",
        "🚪 Manage Rooms",
        "🎓 Manage Students",
        "💰 Manage Fees",
        "🗓️ Attendance",
        "📝 Complaints",
        "🚶 Visitor / Outpass",
    ],
    label_visibility="collapsed",
)

st.sidebar.divider()
if st.sidebar.button("🚪 Log Out", use_container_width=True):
    st.session_state["logged_in"] = False
    st.rerun()

# ---------------- DASHBOARD ----------------
if menu == "📊 Dashboard":
    st.markdown('<div class="page-header">Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Live overview of your hostel</div>', unsafe_allow_html=True)

    stats = get_dashboard_stats()
    c1, c2, c3, c4, c5 = st.columns(5)
    metric_card(c1, "Students", stats["total_students"])
    metric_card(c2, "Rooms", stats["total_rooms"])
    occ_pct = f"{stats['total_occupied']}/{stats['total_capacity']}" if stats["total_capacity"] else "0/0"
    metric_card(c3, "Occupancy", occ_pct)
    metric_card(c4, "Open Complaints", stats["open_complaints"])
    metric_card(c5, "Students Out", stats["students_out"])

    st.write("")
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Room Occupancy")
        rooms_df = get_rooms_df()
        if not rooms_df.empty:
            chart_df = rooms_df.set_index("room_no")[["capacity", "occupied"]]
            st.bar_chart(chart_df)
        else:
            st.info("No rooms added yet.")

    with col_b:
        st.subheader("Fee Status Breakdown")
        fees_df = get_fees_df()
        if not fees_df.empty:
            counts = fees_df["effective_status"].value_counts()
            st.bar_chart(counts)
        else:
            st.info("No fee records yet.")

    st.write("")
    st.subheader("Recent Students")
    students_df = get_students_df()
    if not students_df.empty:
        st.dataframe(students_df, use_container_width=True, hide_index=True)
    else:
        st.info("No students added yet.")

# ---------------- MANAGE ROOMS ----------------
elif menu == "🚪 Manage Rooms":
    st.markdown('<div class="page-header">Manage Rooms</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Add rooms and track occupancy</div>', unsafe_allow_html=True)

    with st.expander("➕ Add New Room", expanded=False):
        with st.form("add_room_form", clear_on_submit=True):
            col1, col2, col3, col4 = st.columns(4)
            room_no = col1.text_input("Room Number")
            capacity = col2.number_input("Capacity", min_value=1, max_value=10, value=2)
            room_type = col3.selectbox("Room Type", ["Non-AC", "AC", "Deluxe"])
            rent = col4.number_input("Monthly Rent (₹)", min_value=0.0, step=500.0)
            submitted = st.form_submit_button("Add Room")
            if submitted:
                if room_no.strip() == "":
                    st.error("Room number cannot be empty.")
                else:
                    ok, msg = add_room(room_no.strip(), capacity, room_type, rent)
                    st.success(msg) if ok else st.error(msg)

    st.subheader("All Rooms")
    rooms_df = get_rooms_df()
    if not rooms_df.empty:
        st.dataframe(rooms_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Export Rooms as CSV",
            rooms_df.to_csv(index=False),
            file_name="rooms.csv",
            mime="text/csv",
        )
    else:
        st.info("No rooms added yet.")

# ---------------- MANAGE STUDENTS ----------------
elif menu == "🎓 Manage Students":
    st.markdown('<div class="page-header">Manage Students</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Add, search, and remove student records</div>', unsafe_allow_html=True)

    with st.expander("➕ Add New Student", expanded=False):
        with st.form("add_student_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            name = col1.text_input("Full Name")
            roll_no = col2.text_input("Roll Number")

            available_rooms = get_available_rooms()
            col3, col4 = st.columns(2)
            room_no = col3.selectbox("Room Number", options=["-- None --"] + available_rooms)
            contact = col4.text_input("Contact Number")
            admission_date = st.date_input("Admission Date", value=date.today())
            submitted = st.form_submit_button("Add Student")

            if submitted:
                if name.strip() == "" or roll_no.strip() == "":
                    st.error("Name and Roll Number are required.")
                elif contact.strip() and not contact.strip().isdigit():
                    st.error("Contact number should contain digits only.")
                else:
                    chosen_room = None if room_no == "-- None --" else room_no
                    ok, msg = add_student(
                        name.strip(), roll_no.strip(), chosen_room,
                        contact.strip(), str(admission_date),
                    )
                    st.success(msg) if ok else st.error(msg)

    st.subheader("🔍 Search Students")
    search_term = st.text_input("Search by name, roll no, or room no", label_visibility="collapsed",
                                 placeholder="Search by name, roll no, or room no")
    students_df = get_students_df(search_term)

    st.subheader("All Students")
    if not students_df.empty:
        st.dataframe(students_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Export Students as CSV",
            students_df.to_csv(index=False),
            file_name="students.csv",
            mime="text/csv",
        )

        st.subheader("🗑️ Delete a Student")
        options = get_student_options()
        selected = st.selectbox("Select student to delete", list(options.keys()))
        if st.button("Delete Student", type="primary"):
            delete_student(options[selected])
            st.success("Student deleted.")
            st.rerun()
    else:
        st.info("No students found.")

# ---------------- MANAGE FEES ----------------
elif menu == "💰 Manage Fees":
    st.markdown('<div class="page-header">Manage Fees</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Status is calculated automatically from the due date</div>', unsafe_allow_html=True)

    options = get_student_options()
    if not options:
        st.warning("Add students first before recording fees.")
    else:
        with st.expander("➕ Add Fee Record", expanded=False):
            with st.form("add_fee_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                selected_student = col1.selectbox("Student", list(options.keys()))
                amount = col2.number_input("Amount (₹)", min_value=0.0, step=100.0)
                due = col3.date_input("Due Date", value=date.today())
                submitted = st.form_submit_button("Add Fee Record")
                if submitted:
                    add_fee_record(options[selected_student], amount, str(due))
                    st.success("Fee record added.")

        st.subheader("All Fee Records")
        fees_df = get_fees_df()
        if not fees_df.empty:
            total_pending = fees_df.loc[fees_df["effective_status"] != "Paid", "amount"].sum()
            overdue_count = (fees_df["effective_status"] == "Overdue").sum()

            c1, c2 = st.columns(2)
            metric_card(c1, "Total Pending Amount", f"₹{total_pending:,.0f}")
            metric_card(c2, "Overdue Records", int(overdue_count))
            st.write("")

            display_df = fees_df.drop(columns=["status"]).rename(columns={"effective_status": "status"})
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Export Fees as CSV",
                display_df.to_csv(index=False),
                file_name="fees.csv",
                mime="text/csv",
            )

            st.subheader("✅ Mark a Fee as Paid")
            unpaid = fees_df[fees_df["effective_status"] != "Paid"]
            if not unpaid.empty:
                unpaid_labels = {
                    f"{row['name']} ({row['roll_no']}) — ₹{row['amount']:.0f} due {row['due_date']}": row["id"]
                    for _, row in unpaid.iterrows()
                }
                pick = st.selectbox("Select record", list(unpaid_labels.keys()))
                if st.button("Mark as Paid", type="primary"):
                    mark_fee_paid(unpaid_labels[pick])
                    st.success("Marked as paid.")
                    st.rerun()
            else:
                st.info("Nothing pending — all fees are paid! 🎉")
        else:
            st.info("No fee records yet.")

# ---------------- ATTENDANCE ----------------
elif menu == "🗓️ Attendance":
    st.markdown('<div class="page-header">Attendance</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Mark daily attendance and track at-risk students</div>', unsafe_allow_html=True)

    options = get_student_options()
    if not options:
        st.warning("Add students first before marking attendance.")
    else:
        with st.form("attendance_form", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            selected_student = col1.selectbox("Student", list(options.keys()))
            att_date = col2.date_input("Date", value=date.today())
            status = col3.selectbox("Status", ["Present", "Absent"])
            submitted = st.form_submit_button("Save Attendance")
            if submitted:
                mark_attendance(options[selected_student], str(att_date), status)
                st.success("Attendance recorded.")

        st.subheader("Attendance Summary")
        summary_df = get_attendance_summary()
        if not summary_df.empty:
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
            at_risk = summary_df[summary_df["Flag"].str.contains("Risk")]
            if not at_risk.empty:
                st.warning(f"{len(at_risk)} student(s) below 75% attendance.")
        else:
            st.info("No attendance marked yet.")

# ---------------- COMPLAINTS ----------------
elif menu == "📝 Complaints":
    st.markdown('<div class="page-header">Complaints</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Log and resolve maintenance or hostel issues</div>', unsafe_allow_html=True)

    options = get_student_options()
    if not options:
        st.warning("Add students first before logging complaints.")
    else:
        with st.expander("➕ Raise a Complaint", expanded=False):
            with st.form("complaint_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                selected_student = col1.selectbox("Student", list(options.keys()))
                category = col2.selectbox("Category", ["Electrical", "Plumbing", "Furniture", "Wi-Fi", "Cleanliness", "Other"])
                priority = col3.selectbox("Priority", ["High", "Medium", "Low"])
                description = st.text_area("Description")
                submitted = st.form_submit_button("Submit Complaint")
                if submitted:
                    if description.strip() == "":
                        st.error("Please describe the issue.")
                    else:
                        add_complaint(options[selected_student], category, description.strip(), priority)
                        st.success("Complaint logged.")

        st.subheader("All Complaints")
        complaints_df = get_complaints_df()
        if not complaints_df.empty:
            st.dataframe(complaints_df, use_container_width=True, hide_index=True)

            st.subheader("🔧 Update Complaint Status")
            open_complaints = complaints_df[complaints_df["status"] != "Resolved"]
            if not open_complaints.empty:
                labels = {
                    f"#{row['id']} — {row['name']} — {row['category']} ({row['priority']})": row["id"]
                    for _, row in open_complaints.iterrows()
                }
                pick = st.selectbox("Select complaint", list(labels.keys()))
                new_status = st.selectbox("New Status", ["Open", "In Progress", "Resolved"])
                if st.button("Update Status", type="primary"):
                    update_complaint_status(labels[pick], new_status)
                    st.success("Status updated.")
                    st.rerun()
            else:
                st.info("All complaints resolved! 🎉")
        else:
            st.info("No complaints logged yet.")

# ---------------- VISITOR / OUTPASS ----------------
elif menu == "🚶 Visitor / Outpass":
    st.markdown('<div class="page-header">Visitor / Outpass Log</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Track students leaving and returning to the hostel</div>', unsafe_allow_html=True)

    options = get_student_options()
    if not options:
        st.warning("Add students first before logging outpasses.")
    else:
        with st.expander("➕ Log an Outpass", expanded=False):
            with st.form("visitor_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                selected_student = col1.selectbox("Student", list(options.keys()))
                purpose = col2.text_input("Purpose")

                col3, col4 = st.columns(2)
                out_date = col3.date_input("Out Date", value=date.today())
                out_time_val = col3.time_input("Out Time")
                exp_date = col4.date_input("Expected Return Date", value=date.today())
                exp_time_val = col4.time_input("Expected Return Time")

                submitted = st.form_submit_button("Log Outpass")
                if submitted:
                    if purpose.strip() == "":
                        st.error("Please enter a purpose.")
                    else:
                        out_dt = f"{out_date} {out_time_val.strftime('%H:%M')}"
                        exp_dt = f"{exp_date} {exp_time_val.strftime('%H:%M')}"
                        add_visitor_log(options[selected_student], purpose.strip(), out_dt, exp_dt)
                        st.success("Outpass logged.")

        st.subheader("All Outpass Records")
        visitors_df = get_visitors_df()
        if not visitors_df.empty:
            overdue_count = (visitors_df["status"].str.contains("Overdue")).sum()
            if overdue_count > 0:
                st.error(f"⚠️ {overdue_count} student(s) overdue to return!")

            st.dataframe(visitors_df, use_container_width=True, hide_index=True)

            st.subheader("✅ Mark as Returned")
            still_out = visitors_df[visitors_df["actual_return"].isna()]
            if not still_out.empty:
                labels = {
                    f"{row['name']} ({row['roll_no']}) — out since {row['out_time']}": row["id"]
                    for _, row in still_out.iterrows()
                }
                pick = st.selectbox("Select record", list(labels.keys()))
                if st.button("Mark Returned", type="primary"):
                    mark_returned(labels[pick])
                    st.success("Marked as returned.")
                    st.rerun()
            else:
                st.info("Everyone is currently checked in.")
        else:
            st.info("No outpass records yet.")
            
            
#       streamlit run hostel_app.py