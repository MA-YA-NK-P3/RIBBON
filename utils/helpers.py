import os
import json
from datetime import datetime
import pytz

def ensure_dir(path):
    """Safely create directory if not exists"""
    os.makedirs(path, exist_ok=True)
    return path

def safe_load_json(filepath):
    """Safely load JSON file, return empty dict/list on error"""
    if not os.path.exists(filepath):
        return {} if filepath.endswith(('.json',)) else []
    
    try:
        if os.path.getsize(filepath) == 0:
            return {} if filepath.endswith(('.json',)) else []
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, (dict, list)) else {}
    except (json.JSONDecodeError, IOError):
        return {} if filepath.endswith(('.json',)) else []

def safe_save_json(filepath, data):
    """Safely save JSON file"""
    ensure_dir(os.path.dirname(filepath))
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_ist_datetime():
    """Get current datetime in IST (India Standard Time)"""
    ist = pytz.timezone('Asia/Kolkata')
    return datetime.now(ist)

def get_ist_date_string():
    """Get current date as YYYY-MM-DD in IST"""
    return get_ist_datetime().strftime("%Y-%m-%d")

def get_ist_time_string():
    """Get current time as HH:MM:SS in IST"""
    return get_ist_datetime().strftime("%H:%M:%S")

def validate_email(email):
    """Basic email validation"""
    return '@' in email and '.' in email.split('@')[-1]

def validate_phone(phone):
    """Validate phone number (10-15 digits)"""
    digits = ''.join(filter(str.isdigit, phone))
    return 10 <= len(digits) <= 15

def chunk_list(lst, chunk_size):
    """Split list into chunks"""
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i + chunk_size]

def dict_to_csv_row(record):
    """Convert dict to CSV-safe row"""
    return {k: str(v).replace(',', ';').replace('\n', ' ') for k, v in record.items()}
