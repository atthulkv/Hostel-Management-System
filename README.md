# 🏠 Hostel Management System

A full-featured Hostel Management System built with **Python**, **Streamlit**, and **SQLite** — designed to help hostel administrators manage students, rooms, fees, attendance, complaints, and visitor logs from a single dashboard.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.60-red)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightgrey)

## ✨ Features

- **🔐 Admin Login** — simple authentication gate to protect the dashboard
- **📊 Live Dashboard** — real-time stats on students, rooms, occupancy, complaints, and fees, with charts
- **🚪 Room Management** — add rooms with type (AC / Non-AC / Deluxe) and rent, auto-tracked occupancy
- **🎓 Student Management** — add, search, and remove student records with room auto-allocation
- **💰 Smart Fee Tracking** — fee status (Paid / Pending / **Overdue**) is calculated automatically from the due date, not set manually
- **🗓️ Attendance Tracking** — mark daily attendance and auto-flag students below 75% attendance as "at risk"
- **📝 Complaint Management** — students' issues are logged by category and priority, with an Open → In Progress → Resolved workflow
- **🚶 Visitor / Outpass Log** — tracks students leaving and returning, automatically flags overdue returns
- **⬇️ CSV Export** — download student, room, and fee data for reporting
- **🎨 Custom UI** — dark themed dashboard with styled metric cards and status badges

## 🛠️ Tech Stack

- **Frontend/App**: [Streamlit](https://streamlit.io)
- **Database**: SQLite (via Python's built-in `sqlite3`)
- **Data handling**: Pandas

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- pip

### Installation

1. Clone the repository
```bash
   git clone https://github.com/atthulkv/Hostel-Management-System.git
   cd Hostel-Management-System
```

2. Install dependencies
```bash
   pip install -r requirements.txt
```

3. Run the app
```bash
   streamlit run hostel_app.py
```

4. Open your browser at `http://localhost:8501`

### Default Login