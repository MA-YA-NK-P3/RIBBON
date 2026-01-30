"""
Google Sheets Integration Module
Handles reading/writing attendance data to Google Sheets
Provides caching for performance optimization
"""

import os
import json
from functools import lru_cache
from datetime import datetime, timedelta
import pandas as pd
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from config import (
    SERVICE_ACCOUNT_FILE, GOOGLE_SHEETS_SCOPES,
    ATTENDANCE_SPREADSHEET_ID, STUDENTS_SPREADSHEET_ID
)
from utils.logger import get_logger
from utils.helpers import safe_load_json, safe_save_json, get_ist_date_string

logger = get_logger(__name__)

class GoogleSheetsManager:
    """Manage Google Sheets operations for attendance"""
    
    def __init__(self, credentials_file=SERVICE_ACCOUNT_FILE):
        """
        Initialize Google Sheets manager
        
        Args:
            credentials_file: Path to service account JSON
        """
        self.credentials_file = credentials_file
        self.service = None
        self.cache_file = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'sheets_cache.json'
        )
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Sheets API service"""
        try:
            if not os.path.exists(self.credentials_file):
                logger.warning("Service account file not found. Set ATTENDANCE_SPREADSHEET_ID in .env")
                return False
            
            credentials = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=GOOGLE_SHEETS_SCOPES
            )
            self.service = build('sheets', 'v4', credentials=credentials)
            logger.info("Google Sheets service initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets: {e}")
            return False
    
    def create_spreadsheet(self, title, sheets=None):
        """
        Create new spreadsheet with specified sheets
        
        Args:
            title: Spreadsheet title
            sheets: List of sheet names
            
        Returns:
            Spreadsheet ID or None
        """
        if not self.service:
            logger.error("Google Sheets service not initialized")
            return None
        
        try:
            request_body = {
                'properties': {'title': title},
                'sheets': [{'properties': {'title': name}} for name in (sheets or ['Sheet1'])]
            }
            
            response = self.service.spreadsheets().create(body=request_body).execute()
            spreadsheet_id = response.get('spreadsheetId')
            logger.info(f"Created spreadsheet: {title} ({spreadsheet_id})")
            return spreadsheet_id
        except HttpError as e:
            logger.error(f"Error creating spreadsheet: {e}")
            return None
    
    def write_attendance_data(self, spreadsheet_id, sheet_name, data):
        """
        Write attendance data to sheet
        
        Args:
            spreadsheet_id: Target spreadsheet ID
            sheet_name: Target sheet name
            data: List of dicts with attendance records
            
        Returns:
            True if successful
        """
        if not self.service:
            logger.error("Google Sheets service not initialized")
            return False
        
        try:
            # Prepare data
            headers = ['Date', 'Student ID', 'Student Name', 'Subject', 'Status', 'Time']
            values = [headers]
            
            for record in data:
                values.append([
                    record.get('date', ''),
                    record.get('student_id', ''),
                    record.get('student_name', ''),
                    record.get('subject', ''),
                    record.get('status', ''),
                    record.get('time', '')
                ])
            
            body = {
                'values': values,
                'majorDimension': 'ROWS'
            }
            
            range_name = f"'{sheet_name}'!A:F"
            result = self.service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='USER_ENTERED',
                body=body
            ).execute()
            
            logger.info(f"Updated {result.get('updatedRows')} rows in {sheet_name}")
            return True
        except HttpError as e:
            logger.error(f"Error writing to sheet: {e}")
            return False
    
    @lru_cache(maxsize=32)
    def read_attendance_data(self, spreadsheet_id, sheet_name='Attendance', date=None):
        """
        Read attendance data from sheet with caching
        
        Args:
            spreadsheet_id: Source spreadsheet ID
            sheet_name: Source sheet name
            date: Optional date filter
            
        Returns:
            List of attendance records
        """
        if not self.service:
            logger.error("Google Sheets service not initialized")
            return []
        
        try:
            range_name = f"'{sheet_name}'!A:F"
            result = self.service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            if not values:
                logger.warning(f"No data in {sheet_name}")
                return []
            
            headers = values[0]
            records = []
            
            for row in values[1:]:
                if len(row) < len(headers):
                    row.extend([''] * (len(headers) - len(row)))
                
                record = dict(zip(headers, row))
                
                # Filter by date if provided
                if date and record.get('Date') != date:
                    continue
                
                records.append(record)
            
            logger.info(f"Read {len(records)} records from {sheet_name}")
            return records
        except HttpError as e:
            logger.error(f"Error reading from sheet: {e}")
            return []
    
    def get_daily_summary(self, spreadsheet_id, date=None):
        """
        Get daily attendance summary
        
        Args:
            spreadsheet_id: Spreadsheet ID
            date: Date string (YYYY-MM-DD)
            
        Returns:
            Dict with attendance statistics
        """
        date = date or get_ist_date_string()
        records = self.read_attendance_data(spreadsheet_id, date=date)
        
        summary = {
            'date': date,
            'total': len(records),
            'present': len([r for r in records if r.get('Status') == 'Present']),
            'absent': len([r for r in records if r.get('Status') == 'Absent']),
            'by_subject': {}
        }
        
        for record in records:
            subject = record.get('Subject', 'Unknown')
            if subject not in summary['by_subject']:
                summary['by_subject'][subject] = {'present': 0, 'absent': 0}
            
            if record.get('Status') == 'Present':
                summary['by_subject'][subject]['present'] += 1
            else:
                summary['by_subject'][subject]['absent'] += 1
        
        return summary
    
    def get_student_attendance_stats(self, spreadsheet_id, student_id, subject=None):
        """
        Get attendance statistics for a student
        
        Args:
            spreadsheet_id: Spreadsheet ID
            student_id: Student ID
            subject: Optional subject filter
            
        Returns:
            Dict with attendance percentage and details
        """
        try:
            records = self.read_attendance_data(spreadsheet_id)
            
            student_records = [
                r for r in records 
                if r.get('Student ID') == student_id
            ]
            
            if subject:
                student_records = [r for r in student_records if r.get('Subject') == subject]
            
            total = len(student_records)
            if total == 0:
                return {'student_id': student_id, 'attendance': 0, 'total': 0, 'present': 0}
            
            present = len([r for r in student_records if r.get('Status') == 'Present'])
            
            return {
                'student_id': student_id,
                'subject': subject,
                'attendance': round((present / total) * 100, 2),
                'present': present,
                'total': total,
                'records': student_records
            }
        except Exception as e:
            logger.error(f"Error calculating student stats: {e}")
            return {}
    
    def export_to_csv(self, spreadsheet_id, output_path):
        """
        Export attendance data to CSV
        
        Args:
            spreadsheet_id: Spreadsheet ID
            output_path: Output CSV file path
            
        Returns:
            True if successful
        """
        try:
            records = self.read_attendance_data(spreadsheet_id)
            
            if not records:
                logger.warning("No records to export")
                return False
            
            df = pd.DataFrame(records)
            df.to_csv(output_path, index=False)
            logger.info(f"Exported {len(records)} records to {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False
    
    def export_to_excel(self, spreadsheet_id, output_path):
        """
        Export attendance data to Excel
        
        Args:
            spreadsheet_id: Spreadsheet ID
            output_path: Output Excel file path
            
        Returns:
            True if successful
        """
        try:
            records = self.read_attendance_data(spreadsheet_id)
            
            if not records:
                logger.warning("No records to export")
                return False
            
            df = pd.DataFrame(records)
            df.to_excel(output_path, index=False)
            logger.info(f"Exported {len(records)} records to {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error exporting to Excel: {e}")
            return False
    
    def clear_cache(self):
        """Clear the LRU cache"""
        self.read_attendance_data.cache_clear()
        logger.info("Cache cleared")


# Global instance
_sheets_manager = None

def get_sheets_manager():
    """Get or create sheets manager instance"""
    global _sheets_manager
    if _sheets_manager is None:
        _sheets_manager = GoogleSheetsManager()
    return _sheets_manager
