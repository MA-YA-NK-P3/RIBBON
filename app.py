"""
Streamlit Face Recognition Attendance System
Production-ready attendance management with face recognition
Features: Google OAuth, Google Sheets, Gmail, WhatsApp, Google Drive backup
"""

import streamlit as st
import cv2
import time
from PIL import Image
import numpy as np
from io import BytesIO

# Import modules
from modules.auth_google import get_auth_manager
from modules.face_engine import learn_face, recognize_faces, draw_boxes, FaceStabilityChecker
from modules.attendance_engine import (
    mark_attendance, get_attendance_status, get_student_attendance_percentage,
    export_attendance_datewise, export_to_csv, export_to_excel
)
from modules.google_sheets import get_sheets_manager
from modules.google_drive import get_drive_manager
from modules.reports import get_email_manager, get_whatsapp_manager, get_report_scheduler
from modules.dashboard import DashboardManager, render_admin_dashboard, render_student_dashboard
from utils.logger import get_logger
from utils.helpers import safe_load_json, get_ist_date_string
from config import SERVICE_ACCOUNT_FILE

logger = get_logger(__name__)

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="Attendance System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Sidebar container */
    [data-testid="stSidebar"] {
        background-color: #2d3139 !important;
        visibility: visible !important;
        display: block !important;
        min-width: 250px !important;
    }
    
    /* Sidebar content */
    [data-testid="stSidebarContent"] {
        display: block !important;
        visibility: visible !important;
    }
    
    /* Text in sidebar */
    [data-testid="stSidebarContent"] h2,
    [data-testid="stSidebarContent"] p,
    [data-testid="stSidebarContent"] label {
        color: #ffffff !important;
        visibility: visible !important;
    }
    
    /* Radio button labels */
    [data-testid="stRadio"] label {
        color: #ffffff !important;
    }
    
    /* Radio button text */
    .stRadio div {
        color: #ffffff !important;
    }
    
    /* Alert text */
    [data-testid="stAlert"] {
        color: #1f2937 !important;
    }
    
    [data-testid="stAlert"] p {
        color: #1f2937 !important;
    }
    
    /* Sidebar divider */
    [data-testid="stSidebar"] hr {
        border-color: rgba(250, 250, 250, 0.2) !important;
    }
    
    /* Ensure sidebar nav is visible */
    [data-testid="stSidebarNav"] {
        display: block !important;
        visibility: visible !important;
    }
    
    /* Tabs styling */
    .stTabs [role="tablist"] {
        gap: 10px;
    }
    
    /* Ensure main content takes proper space */
    .main {
        margin-left: 0 !important;
    }
    
    /* Button styling in sidebar */
    [data-testid="stSidebar"] button {
        width: 100% !important;
        background-color: #3d4147 !important;
        color: #ffffff !important;
        border: 1px solid rgba(250, 250, 250, 0.2) !important;
    }
    
    [data-testid="stSidebar"] button:hover {
        background-color: #4d5158 !important;
    }
</style>
""", unsafe_allow_html=True)

# ==================== SESSION STATE ====================
if "auth_user" not in st.session_state:
    st.session_state.auth_user = None
    st.session_state.auth_role = None

if "face_stability" not in st.session_state:
    st.session_state.face_stability = FaceStabilityChecker()

if "camera_running" not in st.session_state:
    st.session_state.camera_running = False


# ==================== LOGIN SECTION ====================
def show_login_page():
    """Display login interface"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.image("https://via.placeholder.com/200x200?text=Attendance+System", 
                width=150)
        st.title("📚 Attendance System")
        st.markdown("---")
        
        # Simple local login option (for demo)
        st.subheader("🔐 Login")
        
        login_method = st.radio("Choose login method:", 
                               ["Local Credentials", "Google Account"])
        
        if login_method == "Local Credentials":
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Login")
                
                if submit:
                    # Demo credentials
                    demo_users = {
                        "admin": {"password": "admin123", "role": "admin"},
                        "student1": {"password": "student123", "role": "student"}
                    }
                    
                    if username in demo_users and demo_users[username]["password"] == password:
                        st.session_state.auth_user = username
                        st.session_state.auth_role = demo_users[username]["role"]
                        st.success("✅ Login successful!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials. Demo: admin/admin123 or student/student123")
        
        else:  # Google Account
            st.info("🔗 Google OAuth integration requires:\n"
                   "1. Google OAuth credentials in credentials/ folder\n"
                   "2. Set environment variables\n"
                   "See README for setup instructions")
            
            if st.button("🔵 Sign in with Google"):
                st.warning("Google OAuth setup required. See documentation.")


# ==================== ADMIN PANEL ====================
def show_admin_panel():
    """Display admin interface"""
    # Sidebar header
    st.sidebar.markdown("## 👨‍💼 Admin Panel")
    st.sidebar.success(f"✅ Logged in as {st.session_state.auth_user}")
    
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.auth_user = None
        st.session_state.auth_role = None
        st.rerun()
    
    st.sidebar.divider()
    
    # Navigation menu
    menu = st.sidebar.radio("📑 Menu", [
        "Dashboard",
        "Learn Face",
        "View Attendance",
        "Export Data",
        "Manage Reports",
        "Settings"
    ], label_visibility="collapsed")
    
    if menu == "Dashboard":
        render_admin_dashboard(st.session_state.auth_user)
    
    elif menu == "Learn Face":
        show_learn_face_section()
    
    elif menu == "View Attendance":
        show_attendance_records()
    
    elif menu == "Export Data":
        show_export_section()
    
    elif menu == "Manage Reports":
        show_reports_management()
    
    elif menu == "Settings":
        show_admin_settings()


# ==================== STUDENT PANEL ====================
def show_student_panel():
    """Display student interface"""
    # Sidebar header
    st.sidebar.markdown("## 👤 Student Portal")
    st.sidebar.success(f"✅ Logged in as {st.session_state.auth_user}")
    
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.auth_user = None
        st.session_state.auth_role = None
        st.rerun()
    
    st.sidebar.divider()
    
    menu = st.sidebar.radio("📑 Menu", [
        "My Dashboard",
        "Live Attendance",
        "Attendance History"
    ], label_visibility="collapsed")
    
    if menu == "My Dashboard":
        render_student_dashboard(st.session_state.auth_user)
    
    elif menu == "Live Attendance":
        show_live_attendance()
    
    elif menu == "Attendance History":
        show_attendance_history()


# ==================== LEARN FACE SECTION ====================
def show_learn_face_section():
    """Admin section to register student faces"""
    st.title("👤 Learn Student Face")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Upload Photo Method")
        
        student_id = st.text_input("Student ID:", key="upload_student_id")
        student_name = st.text_input("Student Name:", key="upload_student_name")
        
        uploaded_file = st.file_uploader("Upload Student Photo:", 
                                        type=['jpg', 'jpeg', 'png'],
                                        key="student_photo_upload")
        
        if uploaded_file and st.button("📸 Register Face", key="register_face_btn"):
            if student_id:
                with st.spinner("Processing..."):
                    # Save temp file
                    temp_path = f"temp_{student_id}.jpg"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # Learn face
                    success, message = learn_face(temp_path, student_id, student_name)
                    
                    if success:
                        st.success(f"✅ {message}")
                    else:
                        st.error(f"❌ {message}")
                    
                    # Cleanup
                    import os
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
            else:
                st.error("Please enter Student ID")
    
    with col2:
        st.subheader("Webcam Capture Method")
        
        if st.button("📷 Capture from Webcam", key="webcam_capture_btn"):
            st.info("Webcam capture feature - Click button to open camera")
            
            student_id_cam = st.text_input("Student ID (Webcam):", key="webcam_student_id")
            student_name_cam = st.text_input("Student Name (Webcam):", key="webcam_student_name")
            
            if st.button("Capture & Register", key="capture_register_btn"):
                if student_id_cam:
                    st.info("📹 Camera feature requires full app deployment")
                else:
                    st.error("Please enter Student ID")


# ==================== LIVE ATTENDANCE SECTION ====================
def show_live_attendance():
    """Live face recognition attendance marking"""
    st.title("📹 Live Attendance - Face Recognition")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Camera Feed")
        
        subject = st.selectbox("Select Subject:", 
                              ["Mathematics", "Physics", "Chemistry", "English", "History"])
        
        start_button = st.button("🎥 Start Camera")
        stop_button = st.button("⏹️ Stop Camera")
        
        if start_button:
            st.session_state.camera_running = True
        if stop_button:
            st.session_state.camera_running = False
        
        # Camera placeholder
        camera_placeholder = st.empty()
        status_placeholder = st.empty()
        
        if st.session_state.camera_running:
            try:
                cap = cv2.VideoCapture(0)
                
                if not cap.isOpened():
                    st.error("❌ Cannot access camera")
                    st.session_state.camera_running = False
                    return
                
                frame_count = 0
                stability_checker = FaceStabilityChecker()
                
                while st.session_state.camera_running and frame_count < 300:  # 10 sec @ 30fps
                    ret, frame = cap.read()
                    
                    if not ret:
                        break
                    
                    # Recognize faces
                    recognized_faces = recognize_faces(frame)
                    
                    # Draw boxes
                    frame = draw_boxes(frame, recognized_faces)
                    
                    # Check stability and mark attendance
                    ready_to_mark = stability_checker.update(recognized_faces)
                    
                    for student_id in ready_to_mark:
                        success, msg = mark_attendance(student_id, subject,
                                                      timestamp=None)
                        if success:
                            status_placeholder.success(f"✅ Marked: {student_id}")
                        else:
                            status_placeholder.warning(f"⚠️  {msg}")
                    
                    # Display frame
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    camera_placeholder.image(frame_rgb)
                    
                    frame_count += 1
                    time.sleep(0.033)  # ~30 fps
                
                cap.release()
                st.session_state.camera_running = False
            except Exception as e:
                st.error(f"❌ Error: {e}")
                st.session_state.camera_running = False
    
    with col2:
        st.subheader("Statistics")
        
        # Show attendance stats
        try:
            from config import ATTENDANCE_FILE
            data = safe_load_json(ATTENDANCE_FILE)
            today = get_ist_date_string()
            
            if today in data and subject in data[today]:
                today_count = len(data[today][subject])
                st.metric("Marked Present Today", today_count)
        except:
            pass
        
        st.divider()
        st.subheader("Status")
        status = st.session_state.face_stability.get_status()
        st.json(status)


# ==================== ATTENDANCE RECORDS ====================
def show_attendance_records():
    """View attendance records"""
    st.title("📋 Attendance Records")
    
    tab1, tab2, tab3 = st.tabs(["Today", "By Date", "By Student"])
    
    with tab1:
        st.subheader("Today's Attendance")
        
        try:
            from config import ATTENDANCE_FILE
            from modules.attendance_engine import get_daily_summary
            
            summary = get_daily_summary()
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Present", summary['present'])
            col2.metric("Total Classes", summary['total'])
            col3.metric("Attendance %", 
                       f"{round((summary['present']/summary['total']*100), 1)}%" 
                       if summary['total'] > 0 else "0%")
            
            # Show subject breakdown
            if summary['by_subject']:
                st.divider()
                st.write("**Subject Breakdown**")
                
                records = []
                data = safe_load_json(ATTENDANCE_FILE)
                today = get_ist_date_string()
                
                if today in data:
                    for subject, students in data[today].items():
                        for sid, info in students.items():
                            records.append({
                                'Subject': subject,
                                'Student ID': sid,
                                'Name': info.get('name') if isinstance(info, dict) else sid,
                                'Time': info.get('time') if isinstance(info, dict) else info
                            })
                
                if records:
                    import pandas as pd
                    df = pd.DataFrame(records)
                    st.dataframe(df, use_container_width=True)
        except Exception as e:
            st.error(f"Error: {e}")
    
    with tab2:
        st.subheader("Attendance by Date")
        
        date_selected = st.date_input("Select Date:")
        date_str = date_selected.strftime('%Y-%m-%d')
        
        try:
            from config import ATTENDANCE_FILE
            data = safe_load_json(ATTENDANCE_FILE)
            
            if date_str in data:
                records = []
                for subject, students in data[date_str].items():
                    for sid, info in students.items():
                        records.append({
                            'Subject': subject,
                            'Student ID': sid,
                            'Name': info.get('name') if isinstance(info, dict) else sid,
                            'Time': info.get('time') if isinstance(info, dict) else info
                        })
                
                if records:
                    import pandas as pd
                    df = pd.DataFrame(records)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.info("No attendance records for this date")
            else:
                st.info("No data for selected date")
        except Exception as e:
            st.error(f"Error: {e}")
    
    with tab3:
        st.subheader("Attendance by Student")
        
        student_id = st.text_input("Enter Student ID:")
        
        if student_id:
            try:
                stats = get_student_attendance_percentage(student_id)
                
                col1, col2, col3 = st.columns(3)
                col1.metric("Attendance %", f"{stats.get('percentage', 0):.1f}%")
                col2.metric("Present", stats.get('present', 0))
                col3.metric("Total", stats.get('total', 0))
                
                # Show detailed records
                st.divider()
                
                from config import ATTENDANCE_FILE
                data = safe_load_json(ATTENDANCE_FILE)
                records = []
                
                for date_str, day_data in data.items():
                    for subject, students in day_data.items():
                        if student_id in students:
                            info = students[student_id]
                            records.append({
                                'Date': date_str,
                                'Subject': subject,
                                'Time': info.get('time') if isinstance(info, dict) else info,
                                'Status': 'Present'
                            })
                
                if records:
                    import pandas as pd
                    df = pd.DataFrame(records)
                    st.dataframe(df, use_container_width=True)
            except Exception as e:
                st.error(f"Error: {e}")


# ==================== EXPORT SECTION ====================
def show_export_section():
    """Export attendance data"""
    st.title("📥 Export Attendance Data")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 Export to CSV"):
            success, data = export_to_csv()
            if success:
                st.download_button(
                    "⬇️ Download CSV",
                    data,
                    file_name=f"attendance_{get_ist_date_string()}.csv",
                    mime="text/csv"
                )
            else:
                st.error("No data to export")
    
    with col2:
        if st.button("📈 Export to Excel"):
            success, data = export_to_excel()
            if success:
                st.download_button(
                    "⬇️ Download Excel",
                    data,
                    file_name=f"attendance_{get_ist_date_string()}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            else:
                st.error("No data to export")
    
    with col3:
        if st.button("☁️ Backup to Google Drive"):
            with st.spinner("Uploading..."):
                try:
                    from modules.google_drive import get_drive_manager
                    
                    success, csv_data = export_to_csv()
                    if success:
                        drive_manager = get_drive_manager()
                        file_id = drive_manager.backup_attendance_data(csv_data)
                        if file_id:
                            st.success("✅ Backup successful")
                        else:
                            st.error("Backup failed")
                except Exception as e:
                    st.error(f"Error: {e}")


# ==================== REPORTS MANAGEMENT ====================
def show_reports_management():
    """Manage email and WhatsApp reports"""
    st.title("📧 Report Management")
    
    tab1, tab2 = st.tabs(["Email Reports", "WhatsApp Reports"])
    
    with tab1:
        st.subheader("Email Recipients")
        
        scheduler = get_report_scheduler()
        
        col1, col2 = st.columns(2)
        
        with col1:
            email = st.text_input("Email Address:", key="email_input")
            name = st.text_input("Name:", key="email_name_input")
            subject = st.selectbox("Subject:", 
                                  ["All Subjects", "Mathematics", "Physics", "Chemistry"],
                                  key="email_subject_select")
        
        with col2:
            if st.button("➕ Add Email Recipient", key="add_email_btn"):
                if email and name:
                    subject_val = None if subject == "All Subjects" else subject
                    success = scheduler.register_email_recipient(email, name, subject_val)
                    if success:
                        st.success(f"✅ Added {email}")
                    else:
                        st.error("Failed to add recipient")
        
        st.divider()
        st.write("**Current Recipients**")
        
        recipients = scheduler.get_email_recipients()
        if recipients:
            import pandas as pd
            df = pd.DataFrame([
                {'Email': k, 'Name': v.get('name'), 'Subject': v.get('subject', 'All')}
                for k, v in recipients.items()
            ])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No email recipients configured")
    
    with tab2:
        st.subheader("WhatsApp Recipients")
        
        scheduler = get_report_scheduler()
        
        col1, col2 = st.columns(2)
        
        with col1:
            phone = st.text_input("Phone Number (with country code):", key="phone_input")
            wa_name = st.text_input("Name:", key="whatsapp_name_input")
            wa_subject = st.selectbox("Subject (WA):", 
                                     ["All Subjects", "Mathematics", "Physics", "Chemistry"],
                                     key="whatsapp_subject_select")
        
        with col2:
            if st.button("➕ Add WhatsApp Recipient", key="add_whatsapp_btn"):
                if phone and wa_name:
                    subject_val = None if wa_subject == "All Subjects" else wa_subject
                    success = scheduler.register_whatsapp_recipient(phone, wa_name, subject_val)
                    if success:
                        st.success(f"✅ Added {phone}")
                    else:
                        st.error("Failed to add recipient")
        
        st.divider()
        st.write("**Current Recipients**")
        
        recipients = scheduler.get_whatsapp_recipients()
        if recipients:
            import pandas as pd
            df = pd.DataFrame([
                {'Phone': k, 'Name': v.get('name'), 'Subject': v.get('subject', 'All')}
                for k, v in recipients.items()
            ])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No WhatsApp recipients configured")


# ==================== STUDENT ATTENDANCE HISTORY ====================
def show_attendance_history():
    """Show student's attendance history"""
    st.title("📊 My Attendance History")
    
    try:
        stats = get_student_attendance_percentage(st.session_state.auth_user)
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Overall Attendance", f"{stats.get('percentage', 0):.1f}%")
        col2.metric("Classes Attended", stats.get('present', 0))
        col3.metric("Total Classes", stats.get('total', 0))
        
        st.divider()
        
        # Show by subject
        from config import ATTENDANCE_FILE
        from modules.attendance_engine import get_student_attendance_percentage
        
        data = safe_load_json(ATTENDANCE_FILE)
        subjects = set()
        for day_data in data.values():
            subjects.update(day_data.keys())
        
        if subjects:
            st.write("**Subject-wise Attendance**")
            
            subject_stats = []
            for subject in sorted(subjects):
                s_stats = get_student_attendance_percentage(st.session_state.auth_user, subject)
                subject_stats.append({
                    'Subject': subject,
                    'Attendance %': s_stats.get('percentage', 0),
                    'Present': s_stats.get('present', 0),
                    'Total': s_stats.get('total', 0)
                })
            
            if subject_stats:
                import pandas as pd
                df = pd.DataFrame(subject_stats)
                st.dataframe(df, use_container_width=True)
    except Exception as e:
        st.error(f"Error: {e}")


# ==================== ADMIN SETTINGS ====================
def show_admin_settings():
    """Admin settings page"""
    st.title("⚙️ System Settings")
    
    st.info("Configure settings via `config.py` and `.env` file")
    
    tab1, tab2, tab3 = st.tabs(["API Keys", "Attendance Rules", "About"])
    
    with tab1:
        st.subheader("API Configuration")
        st.write("""
        **Required API Keys:**
        - Google Service Account (Sheets, Drive, Gmail)
        - Twilio Account (WhatsApp)
        
        **Setup Instructions:**
        1. Place `service_account.json` in `credentials/` folder
        2. Set environment variables in `.env` file
        3. Restart the application
        """)
    
    with tab2:
        st.subheader("Attendance Rules")
        st.write(f"""
        **Current Configuration:**
        - Minimum attendance threshold: 75%
        - Break timeout: 30 minutes
        - Max faces per frame: 1 (prevents proxy)
        - Face stability: 2 seconds
        - Match threshold: 0.6
        """)
    
    with tab3:
        st.subheader("About")
        st.write("""
        **Streamlit Face Recognition Attendance System**
        
        Version: 1.0.0
        
        **Features:**
        - ✅ Face recognition attendance
        - ✅ Google Sheets integration
        - ✅ Google Drive backup
        - ✅ Email & WhatsApp reports
        - ✅ Admin dashboard
        - ✅ Role-based access control
        
        **Technologies:**
        - Streamlit, OpenCV, face_recognition
        - Google APIs (Sheets, Drive, Gmail)
        - Twilio WhatsApp API
        """)


# ==================== MAIN APP ====================
def main():
    """Main application entry point"""
    
    if not st.session_state.auth_user:
        show_login_page()
    elif st.session_state.auth_role == "admin":
        show_admin_panel()
    elif st.session_state.auth_role == "student":
        show_student_panel()


if __name__ == "__main__":
    main()
