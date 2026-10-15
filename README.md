# Examination Management Portal (MAD-2 V2)

A modern, role-based web application for managing academic examinations, faculty viva slots, student bookings, rubric evaluations, and automated schedules. Built for the **Modern Application Development II (MAD-2)** course project.

---

## Project Overview

The **Examination Management Portal** simplifies and automates the viva-voce and examination workflow across an educational institution. It provides three tailored portals with strict Role-Based Access Control (RBAC):

1. **Admin Portal**:
   - Manage academic departments, courses, and examinations.
   - Assign examiners to examinations with **strict same-department matching** (e.g., CSE courses assigned to CSE faculty only).
   - Manage registered students, view upcoming/completed viva counts, and monitor schedules.
   - Reschedule examination slots or reassign faculty (with safeguards preventing changes to completed exams).
   - Define multi-criterion grading rubrics and publish examination results.

2. **Faculty / Examiner Portal**:
   - View assigned examinations for their department.
   - Create and manage availability slots (date, time, capacity, and meeting links).
   - Conduct viva evaluations using multi-criterion rubric scoring, award marks, and provide qualitative student feedback.

3. **Student Portal**:
   - Discover available examinations with automated **branch/department eligibility validation**.
   - Book examination slots instantly within active booking windows.
   - Live booking state tracking: booked exams are automatically flagged, confirmed, and grayed out with options to filter or hide already-booked exams.
   - Cancel and reschedule viva bookings prior to examination dates.
   - Export comprehensive examination and evaluation history directly as a CSV file.

4. **Automated Background Services (Celery + Redis)**:
   - **Daily Reminder Tasks**: Automated daily morning emails sent to students and examiners with detailed viva schedules and meeting links.
   - **Monthly Activity Reports**: Automated monthly reports generated and delivered to administrators summarizing institution-wide examination metrics.
   - **High-Performance Caching**: Redis caching on examination and course discovery views with automated cache invalidation on database updates.

---

## Architecture & Tech Stack

- **Backend Framework**: Python 3.10+ / Flask (Application Factory & Blueprints)
- **Database & ORM**: SQLAlchemy / SQLite (`instance/exam_portal.db`)
- **Authentication**: Stateless Token Authentication & Role-Based Access Control (RBAC)
- **Task Queue & Scheduler**: Celery 5.x & Celery Beat (using Redis broker)
- **Caching**: Redis
- **Email Service**: SMTP (`Flask-Mail`) for transactional notices and reminder schedules
- **Frontend SPA**: Vue.js 3 (reactive Single Page Application), Bootstrap 5.3, Chart.js
- **Testing**: pytest

---

## Quick Start Guide

### 1. Prerequisites
- Python 3.10+ installed
- Redis / Memurai running on `localhost:6379`

### 2. Setup Virtual Environment
```bash
# Activate existing virtual environment
venv\Scripts\activate

# Install required dependencies
pip install -r requirements.txt
```

### 3. Initialize Database & Seed Demo Data
```bash
python backend/init_db.py
```

### 4. Start Background Services (Optional for Reminders/Reports)
In separate terminal windows:
```bash
# Celery Worker
celery -A backend.tasks.celery worker --loglevel=info -P solo

# Celery Beat Scheduler
celery -A backend.tasks.celery beat --loglevel=info
```

### 5. Launch the Web Application
```bash
python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

