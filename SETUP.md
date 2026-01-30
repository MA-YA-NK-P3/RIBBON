# 🚀 Setup Guide - Streamlit Face Recognition Attendance System

Complete step-by-step guide to get the system running.

## Prerequisites
- Windows/Mac/Linux
- Python 3.10 or higher
- Git (optional)
- Webcam
- Google Account

## Installation Steps

### Step 1: Clone/Download Project
```bash
cd path/to/project
cd attendance_system
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

If face_recognition module fails to install, use pre-compiled wheel:
```bash
pip install dlib-19.24.6-cp310-cp310-win_amd64.whl
```

### Step 4: Create Directories
```bash
mkdir -p credentials data/exports logs
```

### Step 5: Setup Google APIs (Optional but Recommended)

#### Option A: Quick Start (Demo Mode)
Skip this if you just want to test locally. Use demo credentials:
- Username: `admin` / Password: `admin123`
- Username: `student` / Password: `student123`

#### Option B: Setup Google Cloud Project
1. Go to https://console.cloud.google.com/
2. Create new project
3. Enable these APIs:
   - Google Sheets API
   - Google Drive API
   - Gmail API
4. Create Service Account:
   - Go to IAM & Admin → Service Accounts
   - Click "Create Service Account"
   - Generate JSON key
   - Save as `credentials/service_account.json`

#### Option C: Create Google Sheets
1. Go to https://sheets.google.com
2. Create new spreadsheet
3. Copy ID from URL: `https://docs.google.com/spreadsheets/d/{ID}`
4. Share with service account email (found in JSON file)

### Step 6: Configure Environment
```bash
# Copy example file
cp .env.example .env

# Edit .env with your settings
```

Edit `.env`:
```
ATTENDANCE_SPREADSHEET_ID=your_sheet_id_here
STUDENTS_SPREADSHEET_ID=your_students_sheet_id_here
EMAIL_SENDER=your-email@gmail.com
ALLOWED_EMAIL_DOMAINS=gmail.com,example.com
ADMIN_EMAIL_LIST=admin@gmail.com
```

### Step 7: Run Application
```bash
streamlit run app.py
```

The app opens at: `http://localhost:8501`

## Testing the System

### Test 1: Local Login (No API Setup)
1. Click "Local Credentials"
2. Username: `admin`, Password: `admin123`
3. Explore Admin Dashboard

### Test 2: Face Recognition
1. Go to "Learn Face"
2. Upload a photo or use webcam
3. Enter Student ID (e.g., "STU001")
4. Click "Register Face"

### Test 3: Live Attendance
1. Go to "Live Attendance"
2. Select Subject
3. Click "Start Camera"
4. Stand in front of camera

### Test 4: View Records
1. Go to "View Attendance"
2. Check today's attendance
3. Export to CSV or Excel

## Project Structure After Setup

```
attendance_system/
├── app.py                      ✅ Main app
├── config.py                   ✅ Configuration
├── requirements.txt            ✅ Dependencies
├── README.md                   ✅ Documentation
├── .env.example                ✅ Template
├── .gitignore                  ✅ Git config
│
├── credentials/
│   └── service_account.json   ⚙️  Add your Google credentials
│
├── modules/
│   ├── auth_google.py         ✅ Google OAuth
│   ├── face_engine.py         ✅ Face recognition
│   ├── attendance_engine.py   ✅ Attendance logic
│   ├── google_sheets.py       ✅ Sheets API
│   ├── google_drive.py        ✅ Drive backup
│   ├── reports.py             ✅ Email/WhatsApp
│   └── dashboard.py           ✅ UI dashboards
│
├── utils/
│   ├── logger.py              ✅ Logging
│   └── helpers.py             ✅ Utilities
│
├── data/
│   ├── faces.json             (Auto-created)
│   ├── attendance.json        (Auto-created)
│   └── exports/               (Auto-created)
│
└── logs/                       (Auto-created)
```

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'face_recognition'"
**Solution:**
```bash
pip install face-recognition
# Or use pre-compiled wheel:
pip install dlib-19.24.6-cp310-cp310-win_amd64.whl
```

### Issue: "Camera not opening"
**Solution:**
- Check if another app is using camera
- Ensure camera permissions are granted
- Try: `python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"`

### Issue: "Face not recognized"
**Solutions:**
- Ensure photo is clear and well-lit
- Check face was registered in "Learn Face"
- Increase `FACE_STABLE_SECONDS` in config.py
- Adjust `FACE_MATCH_THRESHOLD` (lower = more lenient)

### Issue: "Google API errors"
**Solutions:**
- Verify `service_account.json` exists in `credentials/`
- Check APIs are enabled in Google Cloud Console
- Ensure spreadsheet is shared with service account
- Run in demo mode first (skip OAuth)

### Issue: "Port 8501 already in use"
**Solution:**
```bash
streamlit run app.py --server.port 8502
```

## Common Commands

```bash
# Activate virtual environment
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate      # Windows

# Run app
streamlit run app.py

# View logs
tail -f logs/$(date +%Y-%m-%d).log  # Mac/Linux
Get-Content logs/2026-01-25.log -Wait  # Windows

# Deactivate virtual environment
deactivate
```

## Features Status

- ✅ Face Recognition
- ✅ Attendance Marking
- ✅ CSV/Excel Export
- ✅ Admin Dashboard
- ✅ Student Dashboard
- ✅ Attendance Tracking
- ⚙️  Google Sheets Sync (needs API setup)
- ⚙️  Google Drive Backup (needs API setup)
- ⚙️  Email Reports (needs API setup)
- ⚙️  WhatsApp (needs Twilio account)

## Next Steps

1. **Test locally** with demo credentials
2. **Setup Google APIs** for cloud features
3. **Register student faces** in "Learn Face"
4. **Run live attendance** in classroom
5. **Export and backup** attendance data
6. **Configure reports** for email/WhatsApp

## Support

Check logs for errors:
```bash
cat logs/$(date +%Y-%m-%d).log
```

## Demo Accounts

```
Admin Account
Username: admin
Password: admin123

Student Account
Username: student
Password: student123
```

Enjoy! 🎓
