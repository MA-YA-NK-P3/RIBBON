"""
Dashboard Module
Create interactive charts and dashboards for attendance visualization
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from modules.attendance_engine import (
    get_daily_summary, get_student_attendance_percentage,
    get_subject_statistics, get_range_report
)
from modules.google_sheets import get_sheets_manager
from utils.logger import get_logger
from utils.helpers import get_ist_date_string, get_ist_datetime

logger = get_logger(__name__)


class DashboardManager:
    """Create and manage dashboards"""
    
    def __init__(self):
        """Initialize dashboard manager"""
        self.sheets_manager = get_sheets_manager()
    
    def show_daily_overview(self):
        """Display daily attendance overview"""
        st.subheader("📊 Daily Attendance Overview")
        
        try:
            summary = get_daily_summary()
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Classes", summary['total'])
            
            with col2:
                st.metric("Present", summary['present'],
                         delta=f"{round((summary['present']/summary['total']*100), 1)}%" 
                         if summary['total'] > 0 else "0%")
            
            with col3:
                st.metric("Absent", summary['absent'])
            
            # Charts by subject
            if summary['by_subject']:
                st.divider()
                st.write("**Attendance by Subject**")
                
                subjects = list(summary['by_subject'].keys())
                present_counts = [summary['by_subject'][s]['present'] for s in subjects]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.bar_chart(pd.DataFrame({
                        'Subject': subjects,
                        'Present': present_counts
                    }).set_index('Subject'))
                
                with col2:
                    st.pie_chart(pd.DataFrame({
                        'Subject': subjects,
                        'Count': present_counts
                    }).set_index('Subject'))
        except Exception as e:
            logger.error(f"Error showing daily overview: {e}")
            st.error("Failed to load daily overview")
    
    def show_student_dashboard(self, student_id):
        """Display student's personal attendance dashboard"""
        st.subheader(f"👤 Attendance Dashboard - {student_id}")
        
        try:
            # Overall stats
            col1, col2, col3 = st.columns(3)
            
            overall_stats = get_student_attendance_percentage(student_id)
            
            with col1:
                st.metric("Overall Attendance", 
                         f"{overall_stats.get('percentage', 0):.1f}%",
                         delta="⚠️ Warning" if overall_stats.get('warning') else "✅ Good")
            
            with col2:
                st.metric("Classes Attended", overall_stats.get('present', 0))
            
            with col3:
                st.metric("Total Classes", overall_stats.get('total', 0))
            
            # Subject-wise breakdown
            st.divider()
            st.write("**Subject-wise Attendance**")
            
            # Get all unique subjects from attendance data
            from utils.helpers import safe_load_json
            from config import ATTENDANCE_FILE
            
            data = safe_load_json(ATTENDANCE_FILE)
            subjects = set()
            for day_data in data.values():
                subjects.update(day_data.keys())
            
            subject_stats = []
            for subject in sorted(subjects):
                stats = get_student_attendance_percentage(student_id, subject)
                subject_stats.append({
                    'Subject': subject,
                    'Attendance %': stats.get('percentage', 0),
                    'Present': stats.get('present', 0),
                    'Total': stats.get('total', 0)
                })
            
            if subject_stats:
                df = pd.DataFrame(subject_stats)
                st.dataframe(df, use_container_width=True)
                
                st.bar_chart(df.set_index('Subject')['Attendance %'])
        except Exception as e:
            logger.error(f"Error showing student dashboard: {e}")
            st.error("Failed to load student dashboard")
    
    def show_trend_analysis(self, days=30):
        """Show attendance trends over time"""
        st.subheader(f"📈 Attendance Trends ({days} days)")
        
        try:
            end_date = get_ist_date_string()
            start_date = (get_ist_datetime() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            records = get_range_report(start_date, end_date)
            
            if not records:
                st.info("No attendance data for selected period")
                return
            
            df = pd.DataFrame(records)
            
            # Daily trend
            daily_summary = df.groupby('date').size()
            st.line_chart(daily_summary)
            
            # Subject distribution
            st.write("**Attendance by Subject**")
            subject_summary = df.groupby('subject').size()
            st.bar_chart(subject_summary)
        except Exception as e:
            logger.error(f"Error showing trend analysis: {e}")
            st.error("Failed to load trend analysis")
    
    def show_admin_controls(self):
        """Show admin controls and management options"""
        st.subheader("⚙️ Admin Controls")
        
        try:
            tab1, tab2, tab3, tab4 = st.tabs([
                "Export", "Backup", "Reports", "Settings"
            ])
            
            with tab1:
                st.write("**Export Attendance Data**")
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("Export Today to CSV"):
                        from modules.attendance_engine import export_to_csv
                        success, data = export_to_csv()
                        if success:
                            st.download_button(
                                "📥 Download CSV",
                                data,
                                file_name=f"attendance_{get_ist_date_string()}.csv",
                                mime="text/csv"
                            )
                        else:
                            st.error("No data to export")
                
                with col2:
                    if st.button("Export Today to Excel"):
                        from modules.attendance_engine import export_to_excel
                        success, data = export_to_excel()
                        if success:
                            st.download_button(
                                "📥 Download Excel",
                                data,
                                file_name=f"attendance_{get_ist_date_string()}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                        else:
                            st.error("No data to export")
            
            with tab2:
                st.write("**Google Drive Backup**")
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("Backup Now"):
                        try:
                            from modules.google_drive import get_drive_manager
                            from modules.attendance_engine import export_to_csv
                            
                            success, csv_data = export_to_csv()
                            if success:
                                drive_manager = get_drive_manager()
                                file_id = drive_manager.backup_attendance_data(csv_data)
                                if file_id:
                                    st.success("✅ Backup completed successfully")
                                else:
                                    st.error("Backup failed")
                        except Exception as e:
                            st.error(f"Error during backup: {e}")
                
                with col2:
                    days_to_keep = st.number_input("Clean up backups older than (days):", 
                                                   value=30, min_value=1)
            
            with tab3:
                st.write("**Email & WhatsApp Reports**")
                
                from modules.reports import get_report_scheduler
                scheduler = get_report_scheduler()
                
                # Register email recipient
                email = st.text_input("Email address for reports:")
                name = st.text_input("Recipient name:")
                subject = st.text_input("Subject (leave blank for all):")
                
                if st.button("Register Email Recipient"):
                    if email and name:
                        success = scheduler.register_email_recipient(email, name, subject or None)
                        if success:
                            st.success(f"✅ Registered {email}")
                        else:
                            st.error("Failed to register")
                
                st.divider()
                
                # Register WhatsApp recipient
                st.write("**WhatsApp Recipients**")
                phone = st.text_input("Phone number (with country code, e.g., +91...):")
                wa_name = st.text_input("Name (WhatsApp):")
                wa_subject = st.text_input("Subject (WhatsApp, leave blank for all):")
                
                if st.button("Register WhatsApp Recipient"):
                    if phone and wa_name:
                        success = scheduler.register_whatsapp_recipient(phone, wa_name, wa_subject or None)
                        if success:
                            st.success(f"✅ Registered {phone}")
                        else:
                            st.error("Failed to register")
            
            with tab4:
                st.write("**System Settings**")
                st.info("Configure via config.py and .env file")
        except Exception as e:
            logger.error(f"Error showing admin controls: {e}")
            st.error("Failed to load admin controls")


def render_student_dashboard(user_email):
    """Render dashboard for student user"""
    st.header("📚 Attendance Portal")
    
    dashboard = DashboardManager()
    dashboard.show_student_dashboard(user_email)
    dashboard.show_trend_analysis(days=30)


def render_admin_dashboard(user_name):
    """Render dashboard for admin user"""
    st.header("👨‍💼 Admin Dashboard")
    
    dashboard = DashboardManager()
    
    tab1, tab2, tab3 = st.tabs(["Overview", "Analytics", "Management"])
    
    with tab1:
        dashboard.show_daily_overview()
    
    with tab2:
        dashboard.show_trend_analysis(days=30)
    
    with tab3:
        dashboard.show_admin_controls()
