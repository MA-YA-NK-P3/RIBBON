"""
Google Drive Backup Module
Automatically backup attendance data to Google Drive
Organized by date and subject
"""

import os
import io
from datetime import datetime
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError
from config import SERVICE_ACCOUNT_FILE, GOOGLE_DRIVE_SCOPES, BACKUP_FOLDER_NAME
from utils.logger import get_logger
from utils.helpers import get_ist_date_string, get_ist_datetime

logger = get_logger(__name__)

class GoogleDriveBackupManager:
    """Handle automatic backup of attendance data to Google Drive"""
    
    def __init__(self, credentials_file=SERVICE_ACCOUNT_FILE):
        """
        Initialize Google Drive manager
        
        Args:
            credentials_file: Path to service account JSON
        """
        self.credentials_file = credentials_file
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Drive API service"""
        try:
            if not os.path.exists(self.credentials_file):
                logger.warning("Service account file not found")
                return False
            
            credentials = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=GOOGLE_DRIVE_SCOPES
            )
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("Google Drive service initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Google Drive: {e}")
            return False
    
    def find_or_create_folder(self, folder_name, parent_id=None):
        """
        Find folder by name or create if not exists
        
        Args:
            folder_name: Folder name to find/create
            parent_id: Parent folder ID (None for root)
            
        Returns:
            Folder ID or None
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None
        
        try:
            # Search for folder
            query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            if parent_id:
                query += f" and '{parent_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)',
                pageSize=1
            ).execute()
            
            folders = results.get('files', [])
            if folders:
                logger.info(f"Found folder: {folder_name}")
                return folders[0]['id']
            
            # Create folder if not found
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            if parent_id:
                file_metadata['parents'] = [parent_id]
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            folder_id = folder.get('id')
            logger.info(f"Created folder: {folder_name} ({folder_id})")
            return folder_id
        except HttpError as e:
            logger.error(f"Error managing folder: {e}")
            return None
    
    def upload_file(self, file_path, folder_id=None, file_name=None):
        """
        Upload file to Google Drive
        
        Args:
            file_path: Local file path
            folder_id: Destination folder ID
            file_name: Name for uploaded file (defaults to original name)
            
        Returns:
            File ID or None
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None
        
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None
        
        try:
            file_name = file_name or os.path.basename(file_path)
            
            file_metadata = {'name': file_name}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            with open(file_path, 'rb') as f:
                media = MediaIoBaseUpload(f, mimetype='application/octet-stream')
                
                file = self.service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id'
                ).execute()
            
            file_id = file.get('id')
            logger.info(f"Uploaded file: {file_name} ({file_id})")
            return file_id
        except HttpError as e:
            logger.error(f"Error uploading file: {e}")
            return None
    
    def upload_from_memory(self, content, file_name, folder_id=None, mime_type='text/csv'):
        """
        Upload file from memory (bytes)
        
        Args:
            content: File content (bytes)
            file_name: File name for upload
            folder_id: Destination folder ID
            mime_type: MIME type of file
            
        Returns:
            File ID or None
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None
        
        try:
            file_metadata = {'name': file_name}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            file_stream = io.BytesIO(content)
            media = MediaIoBaseUpload(file_stream, mimetype=mime_type)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            logger.info(f"Uploaded file from memory: {file_name} ({file_id})")
            return file_id
        except HttpError as e:
            logger.error(f"Error uploading file: {e}")
            return None
    
    def backup_attendance_data(self, csv_content, subject=None):
        """
        Backup attendance data to organized folder structure
        
        Structure: Attendance Backups/YYYY-MM/subject_YYYY-MM-DD.csv
        
        Args:
            csv_content: CSV file content (bytes)
            subject: Subject name (optional)
            
        Returns:
            File ID or None
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None
        
        try:
            now = get_ist_datetime()
            year_month = now.strftime("%Y-%m")
            date_str = get_ist_date_string()
            
            # Create folder structure
            backup_root = self.find_or_create_folder(BACKUP_FOLDER_NAME)
            if not backup_root:
                logger.error("Failed to create/find backup root folder")
                return None
            
            year_month_folder = self.find_or_create_folder(year_month, backup_root)
            if not year_month_folder:
                logger.error("Failed to create/find year-month folder")
                return None
            
            # Generate file name
            subject_str = f"_{subject}" if subject else ""
            file_name = f"attendance{subject_str}_{date_str}.csv"
            
            # Upload file
            file_id = self.upload_from_memory(
                csv_content,
                file_name,
                year_month_folder,
                mime_type='text/csv'
            )
            
            return file_id
        except Exception as e:
            logger.error(f"Error backing up attendance data: {e}")
            return None
    
    def delete_file(self, file_id):
        """
        Delete file from Google Drive
        
        Args:
            file_id: File ID to delete
            
        Returns:
            True if successful
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return False
        
        try:
            self.service.files().delete(fileId=file_id).execute()
            logger.info(f"Deleted file: {file_id}")
            return True
        except HttpError as e:
            logger.error(f"Error deleting file: {e}")
            return False
    
    def list_files_in_folder(self, folder_id, max_results=50):
        """
        List files in a folder
        
        Args:
            folder_id: Folder ID
            max_results: Maximum files to return
            
        Returns:
            List of file dictionaries
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return []
        
        try:
            query = f"'{folder_id}' in parents and trashed=false"
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name, createdTime, size)',
                pageSize=max_results,
                orderBy='createdTime desc'
            ).execute()
            
            files = results.get('files', [])
            logger.info(f"Found {len(files)} files in folder")
            return files
        except HttpError as e:
            logger.error(f"Error listing files: {e}")
            return []
    
    def cleanup_old_backups(self, folder_id, days_to_keep=30):
        """
        Delete backups older than specified days
        
        Args:
            folder_id: Folder ID containing backups
            days_to_keep: Number of days to keep backups
            
        Returns:
            Number of deleted files
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return 0
        
        try:
            from datetime import timedelta
            
            files = self.list_files_in_folder(folder_id)
            cutoff_date = (get_ist_datetime() - timedelta(days=days_to_keep))
            
            deleted_count = 0
            for file in files:
                created_time = datetime.fromisoformat(file['createdTime'].replace('Z', '+00:00'))
                if created_time < cutoff_date.replace(tzinfo=created_time.tzinfo):
                    if self.delete_file(file['id']):
                        deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} old backups")
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up backups: {e}")
            return 0


# Global instance
_drive_manager = None

def get_drive_manager():
    """Get or create drive manager instance"""
    global _drive_manager
    if _drive_manager is None:
        _drive_manager = GoogleDriveBackupManager()
    return _drive_manager
