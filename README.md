# 📚 Streamlit Face Recognition Attendance System

A production-ready, feature-rich attendance management system with live face recognition, Google Sheets integration, automated backups, and email/WhatsApp notifications.

## ✨ Features

### 1. **Face Recognition Attendance**
- Live camera feed with real-time face detection
- Automatic attendance marking when face is stable (configurable)
- Bounding boxes with confidence scores
- Prevention of proxy attendance (single face detection)
- Complete recognition logs

### 2. **Google Sheets Integration**
- Real-time sync with Google Sheets
- Automated daily attendance recording
- Easy data access and sharing
- Native Google Workspace integration

### 3. **Google Drive Backup**
- Automatic daily backups to Google Drive
- Organized folder structure: `Attendance Backups/YYYY-MM/subject_date.csv`
- Automatic cleanup of old backups
- Secure cloud storage

### 4. **Email Reports**
- Weekly attendance summaries via Gmail API
- Excel attachments with detailed records
- Configurable recipients
- Scheduled delivery

### 5. **WhatsApp Notifications**
- Attendance summaries via Twilio WhatsApp API
- Real-time notifications
- Easy integration

### 6. **Role-Based Access Control**
- **Admin**: Manage students, view dashboards, configure reports
- **Student**: View personal attendance, access history

### 7. **Interactive Dashboards**
- Daily attendance overview
- Student-wise attendance percentage
- Subject-wise attendance trends
- Charts and visualizations
- Export functionality

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Webcam (for face recognition)
- Google Account (for APIs)
- Twilio Account (optional, for WhatsApp)

### 1. Installation

```bash
# Clone or download the project
cd attendance_system

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Setup Google APIs

#### Step 1: Create Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable APIs:
   - Google Sheets API
   - Google Drive API
   - Gmail API

#### Step 2: Create Service Account
1. Go to IAM & Admin → Service Accounts
2. Create a new service account
3. Generate JSON key and download it
4. Place the file as: `credentials/service_account.json`

#### Step 3: Create Spreadsheets
1. Create a Google Sheet for attendance data
2. Copy its ID from the URL: `https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}`
3. Share the sheet with your service account email

#### Step 4: Configure Environment
```bash
# Copy the example file
cp .env.example .env

# Edit .env with your values
nano .env
```

Configuration template:
```
# Google Sheets
ATTENDANCE_SPREADSHEET_ID=your_sheet_id
STUDENTS_SPREADSHEET_ID=your_students_sheet_id

# Gmail
EMAIL_SENDER=your-email@gmail.com

# Twilio WhatsApp (optional)
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_WHATSAPP_NUMBER=+1234567890

# Authentication
ALLOWED_EMAIL_DOMAINS=gmail.com,example.com
ADMIN_EMAIL_LIST=admin@gmail.com
```

### 3. Running the Application

```bash
# Make sure virtual environment is activated
streamlit run app.py
```

The app will open at `http://localhost:8501`

### 4. Demo Credentials

For testing without Google OAuth:

| User | Password | Role |
|------|----------|------|
| admin | admin123 | Admin |
| student | student123 | Student |

## 📁 Project Structure

```
attendance_system/
├── app.py                          # Main Streamlit application
├── config.py                       # Configuration settings
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── credentials/
│   └── service_account.json       # Google API credentials
├── modules/
│   ├── __init__.py
│   ├── auth_google.py             # Google OAuth authentication
│   ├── face_engine.py             # Face recognition logic
│   ├── attendance_engine.py       # Attendance marking & tracking
│   ├── google_sheets.py           # Google Sheets API integration
│   ├── google_drive.py            # Google Drive backup
│   ├── reports.py                 # Email & WhatsApp reports
│   └── dashboard.py               # Interactive dashboards
├── utils/
│   ├── __init__.py
│   ├── logger.py                  # Logging configuration
│   └── helpers.py                 # Utility functions
├── data/
│   ├── faces.json                 # Face encodings database
│   ├── attendance.json            # Attendance records
│   ├── users.json                 # User database
│   ├── students.json              # Student information
│   ├── attendance_logs.json       # Recognition logs
│   ├── exports/                   # Exported files
│   └── faces/                     # Face images
└── logs/
    └── YYYY-MM-DD.log             # Application logs
```

## 🎯 Usage

### Admin Tasks

#### 1. Register Student Faces
1. Go to "Learn Face" section
2. Upload student photo or capture from webcam
3. System extracts and stores face encoding

#### 2. Run Live Attendance
1. Select subject
2. Click "Start Camera"
3. Students stand in front of camera
4. System automatically marks attendance when face is stable (2 seconds)

#### 3. View and Export Data
1. Check "View Attendance" for daily records
2. Export to CSV or Excel
3. Backup to Google Drive automatically

#### 4. Configure Reports
1. Add email recipients for weekly summaries
2. Add WhatsApp numbers for notifications
3. Set frequency and subjects

### Student Tasks

#### 1. View Personal Dashboard
- Overall attendance percentage
- Subject-wise breakdown
- Attendance trends

#### 2. Participate in Live Attendance
- Stand in front of camera during class
- System recognizes and marks attendance automatically

#### 3. Check Attendance History
- View all past attendance records
- Track attendance by subject

## 🔧 Configuration

### Core Settings (config.py)

```python
# Face Recognition
FACE_MATCH_THRESHOLD = 0.6          # Confidence threshold (0.0-1.0)
FACE_STABLE_SECONDS = 2              # Seconds face must be visible
MAX_FACES_PER_FRAME = 1              # Prevent proxy attendance

# Attendance Rules
MIN_ATTENDANCE_THRESHOLD = 75        # Warning threshold (%)
BREAK_TIMEOUT_MINUTES = 30           # Auto-mark absent if break exceeds

# Backup
BACKUP_FREQUENCY = 'daily'           # 'daily', 'weekly', 'monthly'
```

### Environment Variables (.env)

See `.env.example` for all available options.

## 🔐 Security Best Practices

1. **Service Account Key**: Keep `service_account.json` secure
   ```bash
   # Add to .gitignore
   credentials/service_account.json
   .env
   ```

2. **API Credentials**: Never commit `.env` file with secrets

3. **Database**: Face encodings stored locally in `data/faces.json`

4. **Logging**: All actions logged in `logs/`

## 📊 Data Format

### Attendance Record (JSON)
```json
{
  "2026-01-25": {
    "Mathematics": {
      "STU001": {
        "time": "09:30:45",
        "name": "John Doe"
      }
    }
  }
}
```

### Face Encoding (JSON)
```json
[
  {
    "student_id": "STU001",
    "student_name": "John Doe",
    "encoding": [0.123, 0.456, ...],
    "created_at": 1674623456.789
  }
]
```

## 🐛 Troubleshooting

### Camera Not Working
- Ensure webcam is connected and not used by another app
- Check permissions for camera access
- Try: `cv2.VideoCapture(0)` with different indices (0, 1, 2)

### Face Not Recognized
- Ensure face is well-lit
- Check that face photo was registered (Learn Face section)
- Increase `FACE_STABLE_SECONDS` if detection is unstable
- Lower `FACE_MATCH_THRESHOLD` for lower confidence

### Google Sheets Not Syncing
- Verify `service_account.json` is in `credentials/` folder
- Ensure spreadsheet is shared with service account email
- Check that API is enabled in Google Cloud Console
- Verify `ATTENDANCE_SPREADSHEET_ID` in `.env`

### WhatsApp Not Sending
- Verify Twilio credentials in `.env`
- Ensure WhatsApp is enabled on Twilio account
- Test with valid phone number (include country code)

## 📈 Performance Tips

1. **Face Recognition Speed**
   - Use "hog" model (faster, ~30fps) for real-time
   - Use "cnn" model (slower, ~3fps) for accuracy if needed

2. **Database Optimization**
   - Archive old attendance records monthly
   - Clean up old logs regularly

3. **Google Drive Backups**
   - Configure automatic cleanup via `cleanup_old_backups()`
   - Keep only last 30 days of backups

## 🔄 API Rate Limits

- Google Sheets: 300 requests/minute
- Gmail: 100 messages/day (free tier)
- Twilio: Varies by plan

## 📝 Logging

Logs are stored in `logs/` directory with date-based files.

```
logs/
├── 2026-01-25.log
├── 2026-01-24.log
└── ...
```

View logs:
```bash
# Linux/macOS
tail -f logs/2026-01-25.log

# Windows
Get-Content logs/2026-01-25.log -Wait
```

## 🚀 Deployment

### Heroku
```bash
git init
git add .
git commit -m "Initial commit"
heroku create your-app-name
git push heroku main
```

### Docker
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

## 📞 Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review troubleshooting section above
3. Ensure all dependencies are installed: `pip install -r requirements.txt`

## 📄 License

This project is for educational and institutional use.

## 🎓 Features Implemented

- ✅ Live face recognition with stability checking
- ✅ Automatic attendance marking
- ✅ Google Sheets read/write with caching
- ✅ Google Drive backup system
- ✅ Email reports via Gmail API
- ✅ WhatsApp notifications via Twilio
- ✅ Admin and student dashboards
- ✅ Role-based access control
- ✅ Multiple export formats (CSV, Excel)
- ✅ Comprehensive logging
- ✅ Production-ready error handling

## 🔮 Future Enhancements

- QR code attendance as backup
- Biometric fingerprint support
- Mobile app
- RFID card integration
- Advanced analytics
- Machine learning for class prediction
