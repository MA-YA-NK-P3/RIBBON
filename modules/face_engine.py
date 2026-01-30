"""
Face Recognition Engine
Handle face learning, detection, and recognition
Includes stability checking to prevent duplicate marking
"""

import os
import json
import time
import cv2
import numpy as np
import face_recognition
from config import (
    FACES_FILE, FACE_MATCH_THRESHOLD, FACE_STABLE_SECONDS,
    MAX_FACES_PER_FRAME, ATTENDANCE_LOGS_FILE
)
from utils.logger import get_logger
from utils.helpers import safe_load_json, safe_save_json, get_ist_time_string

logger = get_logger(__name__)


# -------------------------
# Internal helpers
# -------------------------

def _load_faces():
    """Safely load face encodings from JSON"""
    return safe_load_json(FACES_FILE)


def _save_faces(data):
    """Safely save face encodings"""
    safe_save_json(FACES_FILE, data)


def _log_recognition(student_id, subject, status, confidence):
    """Log face recognition attempt"""
    try:
        logs = safe_load_json(ATTENDANCE_LOGS_FILE)
        logs.append({
            'timestamp': get_ist_time_string(),
            'student_id': student_id,
            'subject': subject,
            'status': status,
            'confidence': confidence
        })
        safe_save_json(ATTENDANCE_LOGS_FILE, logs)
    except Exception as e:
        logger.error(f"Error logging recognition: {e}")


# -------------------------
# Learn face
# -------------------------

def learn_face(image_path, student_id, student_name=None):
    """
    Learn a student's face from an image.
    Overwrites existing face for same student_id.
    
    Args:
        image_path: Path to image file
        student_id: Student identifier
        student_name: Optional student name
        
    Returns:
        (bool, str): Success status and message
    """
    try:
        if not os.path.exists(image_path):
            return False, "Image file not found"
        
        img = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(img)
        
        if not encodings:
            return False, "No face detected in image. Please upload a clear face photo."
        
        if len(encodings) > 1:
            return False, "Multiple faces detected. Please upload image with single face."
        
        encoding = encodings[0].astype("float64").tolist()
        
        faces = _load_faces()
        
        # Remove old entry if exists
        faces = [f for f in faces if f.get("student_id") != student_id]
        
        faces.append({
            "student_id": student_id,
            "student_name": student_name or student_id,
            "encoding": encoding,
            "created_at": time.time()
        })
        
        _save_faces(faces)
        logger.info(f"Face learned for student: {student_id}")
        return True, f"Face learned successfully for {student_id}"
    except Exception as e:
        logger.error(f"Error learning face: {e}")
        return False, f"Error: {str(e)}"


# -------------------------
# Recognize faces
# -------------------------

def recognize_faces(frame):
    """
    Detect and recognize faces in a camera frame.
    
    Args:
        frame: OpenCV frame/image
        
    Returns:
        List of dicts with:
        - student_id
        - student_name
        - box (top, right, bottom, left)
        - distance (confidence)
    """
    faces_data = _load_faces()
    if not faces_data:
        return []
    
    known_encodings = []
    known_ids = []
    known_names = []
    
    for f in faces_data:
        if "encoding" in f and "student_id" in f:
            known_encodings.append(np.array(f["encoding"], dtype="float64"))
            known_ids.append(f["student_id"])
            known_names.append(f.get("student_name", f["student_id"]))
    
    if not known_encodings:
        return []
    
    try:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        locations = face_recognition.face_locations(rgb, model="hog")
        encodings = face_recognition.face_encodings(rgb, locations)
        
        # Limit to MAX_FACES_PER_FRAME to prevent proxy attendance
        if len(locations) > MAX_FACES_PER_FRAME:
            logger.warning(f"Multiple faces detected ({len(locations)}), possible proxy attempt")
            return []
        
        results = []
        
        for (top, right, bottom, left), enc in zip(locations, encodings):
            enc = enc.astype("float64")
            distances = face_recognition.face_distance(known_encodings, enc)
            
            best_idx = int(np.argmin(distances))
            best_distance = distances[best_idx]
            
            if best_distance <= FACE_MATCH_THRESHOLD:
                results.append({
                    "student_id": known_ids[best_idx],
                    "student_name": known_names[best_idx],
                    "box": (top, right, bottom, left),
                    "distance": float(best_distance),
                    "confidence": round(100 * (1 - best_distance), 2)
                })
        
        return results
    except Exception as e:
        logger.error(f"Error recognizing faces: {e}")
        return []


def draw_boxes(frame, recognized_faces):
    """
    Draw bounding boxes around detected faces
    
    Args:
        frame: OpenCV frame
        recognized_faces: List of recognized face dicts
        
    Returns:
        Modified frame
    """
    frame_copy = frame.copy()
    
    for face in recognized_faces:
        top, right, bottom, left = face['box']
        confidence = face['confidence']
        name = face['student_name']
        
        # Draw rectangle
        color = (0, 255, 0) if confidence > 80 else (0, 255, 255)
        cv2.rectangle(frame_copy, (left, top), (right, bottom), color, 2)
        
        # Draw name and confidence
        text = f"{name} ({confidence}%)"
        cv2.rectangle(frame_copy, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
        cv2.putText(frame_copy, text, (left + 6, bottom - 6),
                   cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
    
    return frame_copy


class FaceStabilityChecker:
    """Track face stability to prevent duplicate attendance marking"""
    
    def __init__(self, stable_seconds=FACE_STABLE_SECONDS):
        """
        Initialize stability checker
        
        Args:
            stable_seconds: Seconds face must be visible to be marked
        """
        self.stable_seconds = stable_seconds
        self.detected_students = {}
        self.marked_students = set()
    
    def update(self, recognized_faces):
        """
        Update detected faces and check stability
        
        Args:
            recognized_faces: List of currently recognized faces
            
        Returns:
            List of student IDs ready to mark attendance
        """
        current_time = time.time()
        ready_to_mark = []
        
        # Update detection times
        current_ids = set()
        for face in recognized_faces:
            student_id = face['student_id']
            current_ids.add(student_id)
            
            if student_id not in self.detected_students:
                self.detected_students[student_id] = current_time
        
        # Check which students are stable
        for student_id in current_ids:
            if student_id not in self.marked_students:
                detection_time = self.detected_students[student_id]
                elapsed = current_time - detection_time
                
                if elapsed >= self.stable_seconds:
                    ready_to_mark.append(student_id)
                    self.marked_students.add(student_id)
        
        # Remove students not currently detected
        for student_id in list(self.detected_students.keys()):
            if student_id not in current_ids:
                del self.detected_students[student_id]
        
        return ready_to_mark
    
    def mark_attendance(self, student_id):
        """Mark student as having attendance recorded"""
        self.marked_students.add(student_id)
    
    def reset(self):
        """Reset tracker for new session"""
        self.detected_students.clear()
        self.marked_students.clear()
    
    def get_status(self):
        """Get current detection status"""
        return {
            'detected': list(self.detected_students.keys()),
            'marked': list(self.marked_students),
            'pending': [s for s in self.detected_students if s not in self.marked_students]
        }
