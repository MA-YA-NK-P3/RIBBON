"""
Reports Module
Handle email and WhatsApp reports for attendance
Weekly summaries with attachments
"""

import os
import io
import base64
from datetime import datetime, timedelta
import pandas as pd
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email import encoders
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from twilio.rest import Client
from config import (
    SERVICE_ACCOUNT_FILE, GMAIL_SCOPES, EMAIL_SENDER,
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER
)
from utils.logger import get_logger
from utils.helpers import safe_load_json, safe_save_json, validate_email, get_ist_datetime

logger = get_logger(__name__)

class EmailReportManager:
    """Handle email reports via Gmail API"""
    
    def __init__(self, sender_email=EMAIL_SENDER, credentials_file=SERVICE_ACCOUNT_FILE):
        """
        Initialize email manager
        
        Args:
            sender_email: Gmail address to send from
            credentials_file: Service account JSON path
        """
        self.sender_email = sender_email
        self.credentials_file = credentials_file
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service"""
        try:
            if not os.path.exists(self.credentials_file):
                logger.warning("Service account file not found")
                return False
            
            credentials = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=GMAIL_SCOPES
            )
            self.service = build('gmail', 'v1', credentials=credentials)
            logger.info("Gmail service initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Gmail: {e}")
            return False
    
    def send_email(self, to_email, subject, body, attachment=None, attachment_name=None):
        """
        Send email with optional attachment
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body: Email body (HTML supported)
            attachment: Attachment bytes
            attachment_name: Attachment filename
            
        Returns:
            True if successful
        """
        if not self.service:
            logger.error("Gmail service not initialized")
            return False
        
        if not validate_email(to_email):
            logger.error(f"Invalid recipient email: {to_email}")
            return False
        
        try:
            message = MIMEMultipart()
            message['To'] = to_email
            message['From'] = self.sender_email
            message['Subject'] = subject
            
            # Add body
            message.attach(MIMEText(body, 'html'))
            
            # Add attachment if provided
            if attachment and attachment_name:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment)
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename= {attachment_name}')
                message.attach(part)
            
            # Encode and send
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            send_message = {'raw': raw}
            
            result = self.service.users().messages().send(
                userId='me',
                body=send_message
            ).execute()
            
            logger.info(f"Email sent to {to_email}")
            return True
        except HttpError as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    def send_attendance_report(self, to_email, attendance_data, subject_name=None):
        """
        Send formatted attendance report
        
        Args:
            to_email: Recipient email
            attendance_data: List of attendance records
            subject_name: Optional subject name for filtering
            
        Returns:
            True if successful
        """
        try:
            # Filter by subject if provided
            if subject_name:
                attendance_data = [r for r in attendance_data if r.get('Subject') == subject_name]
            
            # Create Excel attachment
            df = pd.DataFrame(attendance_data)
            excel_bytes = io.BytesIO()
            df.to_excel(excel_bytes, index=False)
            excel_bytes.seek(0)
            
            # Create email body
            total = len(attendance_data)
            present = len([r for r in attendance_data if r.get('Status') == 'Present'])
            absent = total - present
            percentage = (present / total * 100) if total > 0 else 0
            
            subject = f"Attendance Report - {subject_name or 'All Subjects'}"
            body = f"""
            <html>
                <body>
                    <h2>Weekly Attendance Report</h2>
                    <p><strong>Subject:</strong> {subject_name or 'All Subjects'}</p>
                    <p><strong>Week of:</strong> {get_ist_datetime().strftime('%Y-%m-%d')}</p>
                    
                    <h3>Summary</h3>
                    <ul>
                        <li>Total Classes: {total}</li>
                        <li>Present: {present}</li>
                        <li>Absent: {absent}</li>
                        <li><strong>Attendance: {percentage:.1f}%</strong></li>
                    </ul>
                    
                    <p>Detailed report attached.</p>
                </body>
            </html>
            """
            
            return self.send_email(
                to_email,
                subject,
                body,
                excel_bytes.getvalue(),
                f"attendance_report_{get_ist_datetime().strftime('%Y-%m-%d')}.xlsx"
            )
        except Exception as e:
            logger.error(f"Error sending attendance report: {e}")
            return False


class WhatsAppReportManager:
    """Handle WhatsApp reports via Twilio"""
    
    def __init__(self, account_sid=TWILIO_ACCOUNT_SID, auth_token=TWILIO_AUTH_TOKEN,
                 from_number=TWILIO_WHATSAPP_NUMBER):
        """
        Initialize WhatsApp manager
        
        Args:
            account_sid: Twilio account SID
            auth_token: Twilio auth token
            from_number: Twilio WhatsApp phone number
        """
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_number = from_number
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Twilio client"""
        try:
            if not self.account_sid or not self.auth_token:
                logger.warning("Twilio credentials not configured")
                return False
            
            self.client = Client(self.account_sid, self.auth_token)
            logger.info("Twilio WhatsApp client initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Twilio: {e}")
            return False
    
    def send_message(self, to_number, message):
        """
        Send WhatsApp message
        
        Args:
            to_number: Recipient WhatsApp number (with country code)
            message: Message text
            
        Returns:
            True if successful
        """
        if not self.client:
            logger.error("Twilio client not initialized")
            return False
        
        try:
            # Format WhatsApp numbers
            from_whatsapp = f"whatsapp:{self.from_number}"
            to_whatsapp = f"whatsapp:{to_number}"
            
            msg = self.client.messages.create(
                body=message,
                from_=from_whatsapp,
                to=to_whatsapp
            )
            
            logger.info(f"WhatsApp message sent to {to_number}")
            return True
        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {e}")
            return False
    
    def send_attendance_summary(self, to_number, attendance_percentage, subject_name=None):
        """
        Send attendance summary via WhatsApp
        
        Args:
            to_number: Recipient WhatsApp number
            attendance_percentage: Attendance percentage
            subject_name: Optional subject name
            
        Returns:
            True if successful
        """
        subject_info = f"\nSubject: {subject_name}" if subject_name else ""
        
        message = f"""📊 Attendance Summary{subject_info}

Attendance: {attendance_percentage:.1f}%

{'✅ Good attendance!' if attendance_percentage >= 75 else '⚠️ Attendance is below threshold'}

For more details, check your email or the portal."""
        
        return self.send_message(to_number, message)


class ReportScheduler:
    """Handle scheduled report generation and sending"""
    
    def __init__(self):
        """Initialize report scheduler"""
        self.schedule_file = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'report_schedule.json'
        )
        os.makedirs(os.path.dirname(self.schedule_file), exist_ok=True)
    
    def register_email_recipient(self, email, name, subject=None, role='student'):
        """
        Register email recipient for reports
        
        Args:
            email: Recipient email
            name: Recipient name
            subject: Optional subject (None for all)
            role: 'admin' or 'student'
            
        Returns:
            True if registered
        """
        try:
            if not validate_email(email):
                logger.error(f"Invalid email: {email}")
                return False
            
            schedule = safe_load_json(self.schedule_file)
            
            if 'email_recipients' not in schedule:
                schedule['email_recipients'] = {}
            
            schedule['email_recipients'][email] = {
                'name': name,
                'subject': subject,
                'role': role,
                'registered_at': get_ist_datetime().isoformat()
            }
            
            safe_save_json(self.schedule_file, schedule)
            logger.info(f"Registered email recipient: {email}")
            return True
        except Exception as e:
            logger.error(f"Error registering recipient: {e}")
            return False
    
    def register_whatsapp_recipient(self, phone_number, name, subject=None):
        """
        Register WhatsApp recipient for reports
        
        Args:
            phone_number: WhatsApp number with country code
            name: Recipient name
            subject: Optional subject (None for all)
            
        Returns:
            True if registered
        """
        try:
            schedule = safe_load_json(self.schedule_file)
            
            if 'whatsapp_recipients' not in schedule:
                schedule['whatsapp_recipients'] = {}
            
            schedule['whatsapp_recipients'][phone_number] = {
                'name': name,
                'subject': subject,
                'registered_at': get_ist_datetime().isoformat()
            }
            
            safe_save_json(self.schedule_file, schedule)
            logger.info(f"Registered WhatsApp recipient: {phone_number}")
            return True
        except Exception as e:
            logger.error(f"Error registering WhatsApp recipient: {e}")
            return False
    
    def get_email_recipients(self):
        """Get all registered email recipients"""
        schedule = safe_load_json(self.schedule_file)
        return schedule.get('email_recipients', {})
    
    def get_whatsapp_recipients(self):
        """Get all registered WhatsApp recipients"""
        schedule = safe_load_json(self.schedule_file)
        return schedule.get('whatsapp_recipients', {})


# Global instances
_email_manager = None
_whatsapp_manager = None
_scheduler = None

def get_email_manager():
    """Get or create email manager"""
    global _email_manager
    if _email_manager is None:
        _email_manager = EmailReportManager()
    return _email_manager

def get_whatsapp_manager():
    """Get or create WhatsApp manager"""
    global _whatsapp_manager
    if _whatsapp_manager is None:
        _whatsapp_manager = WhatsAppReportManager()
    return _whatsapp_manager

def get_report_scheduler():
    """Get or create report scheduler"""
    global _scheduler
    if _scheduler is None:
        _scheduler = ReportScheduler()
    return _scheduler
