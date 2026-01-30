"""
Attendance Engine
Core attendance marking, tracking, and reporting logic
Handles Google Sheets synchronization and backup
"""

import os
import json
import csv
import io
from datetime import datetime, timedelta
from openpyxl import Workbook
import pandas as pd
from config import (
    ATTENDANCE_FILE, DATA_DIR, EXPORT_DIR, ATTENDANCE_LOGS_FILE,
    BREAK_TIMEOUT_MINUTES, MIN_ATTENDANCE_THRESHOLD
)
from utils.logger import get_logger
from utils.helpers import (
    safe_load_json, safe_save_json, get_ist_date_string,
    get_ist_time_string, get_ist_datetime
)

logger = get_logger(__name__)


# ========================
# Attendance Marking
# ========================

def mark_attendance(student_id, subject, student_name=None, timestamp=None):
    """
    Mark attendance for a student (once per date per subject)
    Prevents duplicate marking
    
    Args:
        student_id: Student identifier
        subject: Subject name
        student_name: Optional student name
        timestamp: Optional timestamp (defaults to now)
        
    Returns:
        (bool, str): Success status and message
    """
    try:
        today = get_ist_date_string()
        now = timestamp or get_ist_time_string()
        
        data = safe_load_json(ATTENDANCE_FILE)
        
        # Ensure date key exists
        if today not in data:
            data[today] = {}
        
        # Ensure subject key exists
        if subject not in data[today]:
            data[today][subject] = {}
        
        # Check if already marked
        if student_id in data[today][subject]:
            return False, f"Already marked present for {subject} today"
        
        # Mark attendance
        data[today][subject][student_id] = {
            'time': now,
            'name': student_name or student_id
        }
        
        safe_save_json(ATTENDANCE_FILE, data)
        logger.info(f"Attendance marked: {student_id} - {subject}")
        return True, "Attendance marked successfully"
    except Exception as e:
        logger.error(f"Error marking attendance: {e}")
        return False, f"Error: {str(e)}"


def get_attendance_status(student_id, subject, date=None):
    """
    Check if student is marked present
    
    Args:
        student_id: Student ID
        subject: Subject name
        date: Date to check (defaults to today)
        
    Returns:
        Bool or dict with attendance details
    """
    date = date or get_ist_date_string()
    data = safe_load_json(ATTENDANCE_FILE)
    
    if date in data and subject in data[date]:
        if student_id in data[date][subject]:
            return data[date][subject][student_id]
    
    return None


# ========================
# Attendance Statistics
# ========================

def get_daily_summary(date=None, subject=None):
    """
    Get daily attendance summary
    
    Args:
        date: Date to summarize (defaults to today)
        subject: Optional subject filter
        
    Returns:
        Dict with attendance statistics
    """
    date = date or get_ist_date_string()
    data = safe_load_json(ATTENDANCE_FILE)
    
    if date not in data:
        return {'date': date, 'total': 0, 'present': 0, 'absent': 0, 'by_subject': {}}
    
    daily_data = data[date]
    
    summary = {
        'date': date,
        'total': 0,
        'present': 0,
        'absent': 0,
        'by_subject': {}
    }
    
    for subj, students in daily_data.items():
        if subject and subj != subject:
            continue
        
        present = len(students)
        summary['present'] += present
        summary['total'] += present
        summary['by_subject'][subj] = {
            'present': present,
            'percentage': 100.0  # Will be calculated by frontend
        }
    
    return summary


def get_student_attendance_percentage(student_id, subject=None, days=None):
    """
    Calculate attendance percentage for a student
    
    Args:
        student_id: Student ID
        subject: Optional subject filter
        days: Number of days to look back (None = all)
        
    Returns:
        Dict with attendance stats
    """
    try:
        data = safe_load_json(ATTENDANCE_FILE)
        
        present_count = 0
        total_classes = 0
        
        # Filter dates
        if days:
            cutoff_date = (get_ist_datetime() - timedelta(days=days)).date()
        
        for date_str, day_data in data.items():
            if days:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                if date_obj < cutoff_date:
                    continue
            
            for subj, students in day_data.items():
                if subject and subj != subject:
                    continue
                
                total_classes += 1
                
                if student_id in students:
                    present_count += 1
        
        percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
        
        return {
            'student_id': student_id,
            'subject': subject,
            'present': present_count,
            'total': total_classes,
            'percentage': round(percentage, 2),
            'warning': percentage < MIN_ATTENDANCE_THRESHOLD
        }
    except Exception as e:
        logger.error(f"Error calculating attendance percentage: {e}")
        return {}


def get_subject_statistics(subject, date=None):
    """
    Get statistics for a specific subject
    
    Args:
        subject: Subject name
        date: Optional date filter
        
    Returns:
        Dict with subject statistics
    """
    data = safe_load_json(ATTENDANCE_FILE)
    
    stats = {
        'subject': subject,
        'dates': {},
        'total_students': set(),
        'average_attendance': 0
    }
    
    for date_str, day_data in data.items():
        if date and date_str != date:
            continue
        
        if subject in day_data:
            students = day_data[subject]
            stats['dates'][date_str] = len(students)
            stats['total_students'].update(students.keys())
    
    if stats['dates']:
        stats['average_attendance'] = sum(stats['dates'].values()) / len(stats['dates'])
    
    stats['total_students'] = len(stats['total_students'])
    return stats


# ========================
# Export Functions
# ========================

def export_to_csv(date=None, subject=None):
    """
    Export attendance to CSV format
    
    Args:
        date: Date to export (defaults to today)
        subject: Optional subject filter
        
    Returns:
        (bool, bytes): Success and CSV bytes
    """
    try:
        date = date or get_ist_date_string()
        data = safe_load_json(ATTENDANCE_FILE)
        
        if date not in data:
            logger.warning(f"No attendance data for {date}")
            return False, None
        
        # Prepare rows
        rows = []
        for subj, students in data[date].items():
            if subject and subj != subject:
                continue
            
            for sid, info in students.items():
                if isinstance(info, dict):
                    time = info.get('time', '')
                    name = info.get('name', sid)
                else:
                    time = info
                    name = sid
                
                rows.append({
                    'Date': date,
                    'Subject': subj,
                    'Student ID': sid,
                    'Student Name': name,
                    'Time': time,
                    'Status': 'Present'
                })
        
        # Create CSV
        output = io.StringIO()
        if rows:
            df = pd.DataFrame(rows)
            csv_data = df.to_csv(index=False).encode('utf-8')
            return True, csv_data
        
        return False, None
    except Exception as e:
        logger.error(f"Error exporting to CSV: {e}")
        return False, None


def export_to_excel(date=None, subject=None):
    """
    Export attendance to Excel format
    
    Args:
        date: Date to export (defaults to today)
        subject: Optional subject filter
        
    Returns:
        (bool, bytes): Success and Excel bytes
    """
    try:
        date = date or get_ist_date_string()
        data = safe_load_json(ATTENDANCE_FILE)
        
        if date not in data:
            logger.warning(f"No attendance data for {date}")
            return False, None
        
        # Prepare rows
        rows = []
        for subj, students in data[date].items():
            if subject and subj != subject:
                continue
            
            for sid, info in students.items():
                if isinstance(info, dict):
                    time = info.get('time', '')
                    name = info.get('name', sid)
                else:
                    time = info
                    name = sid
                
                rows.append({
                    'Date': date,
                    'Subject': subj,
                    'Student ID': sid,
                    'Student Name': name,
                    'Time': time,
                    'Status': 'Present'
                })
        
        # Create Excel
        output = io.BytesIO()
        if rows:
            df = pd.DataFrame(rows)
            df.to_excel(output, index=False)
            output.seek(0)
            return True, output.getvalue()
        
        return False, None
    except Exception as e:
        logger.error(f"Error exporting to Excel: {e}")
        return False, None


def export_attendance_datewise(date=None):
    """
    Export attendance files (CSV + Excel) for a date
    
    Args:
        date: Date to export (defaults to today)
        
    Returns:
        (bool, dict): Success and file paths
    """
    try:
        date = date or get_ist_date_string()
        os.makedirs(EXPORT_DIR, exist_ok=True)
        
        csv_success, csv_bytes = export_to_csv(date)
        excel_success, excel_bytes = export_to_excel(date)
        
        result = {}
        
        if csv_success:
            csv_path = os.path.join(EXPORT_DIR, f"attendance_{date}.csv")
            with open(csv_path, 'wb') as f:
                f.write(csv_bytes)
            result['csv'] = csv_path
        
        if excel_success:
            excel_path = os.path.join(EXPORT_DIR, f"attendance_{date}.xlsx")
            with open(excel_path, 'wb') as f:
                f.write(excel_bytes)
            result['excel'] = excel_path
        
        if result:
            logger.info(f"Exported attendance for {date}")
            return True, result
        else:
            return False, "No data to export"
    except Exception as e:
        logger.error(f"Error exporting attendance: {e}")
        return False, f"Error: {str(e)}"


def get_range_report(start_date, end_date, student_id=None, subject=None):
    """
    Get attendance report for a date range
    
    Args:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        student_id: Optional student filter
        subject: Optional subject filter
        
    Returns:
        List of attendance records
    """
    try:
        data = safe_load_json(ATTENDANCE_FILE)
        records = []
        
        for date_str, day_data in data.items():
            if not (start_date <= date_str <= end_date):
                continue
            
            for subj, students in day_data.items():
                if subject and subj != subject:
                    continue
                
                for sid, info in students.items():
                    if student_id and sid != student_id:
                        continue
                    
                    if isinstance(info, dict):
                        time = info.get('time', '')
                        name = info.get('name', sid)
                    else:
                        time = info
                        name = sid
                    
                    records.append({
                        'date': date_str,
                        'subject': subj,
                        'student_id': sid,
                        'student_name': name,
                        'time': time
                    })
        
        return records
    except Exception as e:
        logger.error(f"Error getting range report: {e}")
        return []
