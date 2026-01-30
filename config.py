import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ==================== PATHS ====================
DATA_DIR = os.path.join(BASE_DIR, "data")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")
LOG_DIR = os.path.join(BASE_DIR, "logs")
CREDENTIALS_DIR = os.path.join(BASE_DIR, "credentials")

# Data files
USERS_FILE = os.path.join(DATA_DIR, "users.json")
STUDENTS_FILE = os.path.join(DATA_DIR, "students.json")
FACES_FILE = os.path.join(DATA_DIR, "faces.json")
ATTENDANCE_FILE = os.path.join(DATA_DIR, "attendance.json")
SUBJECTS_FILE = os.path.join(DATA_DIR, "subjects.json")
ATTENDANCE_LOGS_FILE = os.path.join(DATA_DIR, "attendance_logs.json")

# Credentials
SERVICE_ACCOUNT_FILE = os.path.join(CREDENTIALS_DIR, "service_account.json")

# ==================== FACE RECOGNITION ====================
FACE_MATCH_THRESHOLD = 0.6
FACE_STABLE_SECONDS = 2
FACE_DETECTION_CONFIDENCE = 0.8

# ==================== GOOGLE SHEETS ====================
GOOGLE_SHEETS_SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Spreadsheet IDs (configure these after creating sheets)
ATTENDANCE_SPREADSHEET_ID = os.getenv('ATTENDANCE_SPREADSHEET_ID', '')
STUDENTS_SPREADSHEET_ID = os.getenv('STUDENTS_SPREADSHEET_ID', '')

# ==================== GOOGLE DRIVE ====================
GOOGLE_DRIVE_SCOPES = ['https://www.googleapis.com/auth/drive']
BACKUP_FOLDER_NAME = 'Attendance Backups'
BACKUP_FREQUENCY = 'daily'  # 'daily', 'weekly', 'monthly'

# ==================== EMAIL CONFIGURATION ====================
GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.send']
EMAIL_SENDER = os.getenv('EMAIL_SENDER', '')
REPORT_FREQUENCY = 'weekly'  # 'daily', 'weekly', 'monthly'
REPORT_DAY = 5  # Friday (0=Monday, 4=Friday, 6=Sunday)

# ==================== WHATSAPP CONFIGURATION ====================
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER', '')

# ==================== AUTHENTICATION ====================
ALLOWED_EMAIL_DOMAINS = os.getenv('ALLOWED_EMAIL_DOMAINS', 'gmail.com').split(',')
ADMIN_EMAIL_LIST = os.getenv('ADMIN_EMAIL_LIST', '').split(',') if os.getenv('ADMIN_EMAIL_LIST') else []

# ==================== ATTENDANCE CONFIG ====================
MIN_ATTENDANCE_THRESHOLD = 75  # Minimum attendance percentage
BREAK_TIMEOUT_MINUTES = 30  # Auto-mark absent if break exceeds this
MAX_FACES_PER_FRAME = 1  # Prevent proxy attendance

# ==================== STREAMLIT CONFIG ====================
STREAMLIT_THEME = "light"
CHART_HEIGHT = 400

# ==================== ENSURE DIRECTORIES ====================
for directory in [DATA_DIR, EXPORT_DIR, LOG_DIR, CREDENTIALS_DIR]:
    os.makedirs(directory, exist_ok=True)
