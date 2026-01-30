# 🎯 Quick Reference Card

## 📦 Installation & Running

```bash
# 1. Navigate to project
cd attendance_system

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run application
streamlit run app.py
```

**App opens at**: `http://localhost:8501`

---

## 🔐 Demo Credentials

| User | Pass | Role |
|------|------|------|
| admin | admin123 | Full access |
| student | student123 | View only |

---

## 📊 Module Quick Links

| Module | Purpose |
|--------|---------|
| `app.py` | Main UI application |
| `config.py` | All settings |
| `auth_google.py` | Google OAuth |
| `face_engine.py` | Face recognition |
| `attendance_engine.py` | Attendance logic |
| `google_sheets.py` | Sheets API |
| `google_drive.py` | Drive backup |
| `reports.py` | Email/WhatsApp |
| `dashboard.py` | Dashboards |

---

## ✨ Key Features

✅ **Face Recognition** - Real-time detection  
✅ **Attendance Marking** - Auto-mark when stable  
✅ **Google Sheets** - Cloud sync  
✅ **Google Drive** - Auto backup  
✅ **Email Reports** - Weekly summaries  
✅ **WhatsApp Alerts** - Instant notifications  
✅ **Admin Dashboard** - Full analytics  
✅ **Export Data** - CSV/Excel  
✅ **Logging** - Complete audit trail  

---

## 🎓 Admin Workflow

1. **Register Faces**
   - Navigate: Menu → Learn Face
   - Upload photo → Enter ID → Register

2. **Mark Attendance**
   - Navigate: Menu → Live Attendance
   - Select subject → Start camera
   - System auto-marks when face is stable

3. **View Records**
   - Navigate: Menu → View Attendance
   - Select date → See all records

4. **Export Data**
   - Navigate: Menu → Export Data
   - Choose format (CSV/Excel/Drive)
   - Download or backup

5. **Configure Reports**
   - Navigate: Menu → Manage Reports
   - Add email recipients
   - Add WhatsApp recipients

---

## 📱 Student Workflow

1. **View Dashboard**
   - Navigate: Menu → My Dashboard
   - See attendance % and trends

2. **Attend Class**
   - Navigate: Menu → Live Attendance
   - Stand in front of camera
   - System marks you automatically

3. **Check History**
   - Navigate: Menu → Attendance History
   - View all past attendance records

---

## 🔧 Configuration

Edit `config.py` to adjust:
```python
FACE_MATCH_THRESHOLD = 0.6      # Detection confidence
FACE_STABLE_SECONDS = 2          # Time before marking
MAX_FACES_PER_FRAME = 1          # Prevent proxy
MIN_ATTENDANCE_THRESHOLD = 75    # Warning level
```

---

## 🌐 Google API Setup

**Only needed for cloud features**

1. Create Google Cloud project
2. Enable: Sheets, Drive, Gmail APIs
3. Create Service Account → Download JSON
4. Save as: `credentials/service_account.json`
5. Create Google Sheet → Copy ID
6. Add to `.env`:
   ```
   ATTENDANCE_SPREADSHEET_ID=your_id
   EMAIL_SENDER=your_email@gmail.com
   ```

---

## 📂 Project Files

```
attendance_system/
├── app.py                    ← Run this
├── config.py                 ← Edit for settings
├── requirements.txt          ← Dependencies
├── README.md                 ← Full guide
├── SETUP.md                  ← Setup steps
├── INDEX.md                  ← Documentation
├── modules/                  ← Core logic
├── utils/                    ← Helpers
├── data/                     ← Storage
├── logs/                     ← Application logs
└── credentials/              ← API keys
```

---

## 🐛 Quick Troubleshooting

**Camera not working?**
- Check connection and permissions
- Try: `python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"`

**Face not recognized?**
- Ensure good lighting
- Check face is registered
- Lower `FACE_MATCH_THRESHOLD` in config

**Port 8501 busy?**
- Use: `streamlit run app.py --server.port 8502`

**Import errors?**
- Run: `pip install -r requirements.txt`
- Or: `pip install face-recognition dlib opencv-python streamlit`

---

## 📊 Data Files

| File | Purpose |
|------|---------|
| `data/faces.json` | Face encodings |
| `data/attendance.json` | Attendance records |
| `data/users.json` | User accounts |
| `logs/YYYY-MM-DD.log` | Application logs |

---

## 🎯 Next Steps

- [ ] Install dependencies
- [ ] Run `streamlit run app.py`
- [ ] Login with admin/admin123
- [ ] Register a test face
- [ ] Test attendance marking
- [ ] Export a report
- [ ] (Optional) Setup Google APIs

---

## 💡 Tips

- Use HOG model for real-time (faster)
- Use CNN model for accuracy (slower)
- Increase camera height for better angles
- Good lighting improves recognition
- Increase `FACE_STABLE_SECONDS` if detection is jumpy
- Archive old logs monthly to save space

---

## 📞 Help

Check these files in order:
1. [SETUP.md](SETUP.md) - Installation help
2. [README.md](README.md) - Feature documentation
3. `logs/` - Application errors
4. [INDEX.md](INDEX.md) - Full documentation

---

**Version**: 1.0.0  
**Status**: ✅ Production Ready  
**Last Updated**: January 2026

Enjoy! 🎓
