"""
Google OAuth 2.0 Authentication Module
Handles user authentication via Google Sign-In
Role-based access control (Admin / Student)
"""

import os
import json
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from config import SERVICE_ACCOUNT_FILE, ADMIN_EMAIL_LIST, ALLOWED_EMAIL_DOMAINS
from utils.logger import get_logger
from utils.helpers import safe_load_json, safe_save_json, validate_email

logger = get_logger(__name__)

class GoogleAuthManager:
    """Handle Google OAuth authentication and role management"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile'
    ]
    
    def __init__(self, credentials_file=None):
        """
        Initialize OAuth manager
        
        Args:
            credentials_file: Path to Google OAuth credentials JSON file
        """
        self.credentials_file = credentials_file
        self.users_db = os.path.join(os.path.dirname(__file__), 'data', 'oauth_users.json')
        os.makedirs(os.path.dirname(self.users_db), exist_ok=True)
    
    def create_auth_flow(self, scopes=None, redirect_uri='http://localhost:8501'):
        """
        Create OAuth 2.0 flow for authentication
        
        Args:
            scopes: List of OAuth scopes
            redirect_uri: Redirect URI after authentication
            
        Returns:
            Flow object
        """
        if not self.credentials_file or not os.path.exists(self.credentials_file):
            logger.error("OAuth credentials file not found")
            return None
        
        try:
            flow = Flow.from_client_secrets_file(
                self.credentials_file,
                scopes=scopes or self.SCOPES,
                redirect_uri=redirect_uri
            )
            return flow
        except Exception as e:
            logger.error(f"Error creating auth flow: {e}")
            return None
    
    def get_authorization_url(self, flow):
        """Get the authorization URL for user to click"""
        try:
            auth_url, state = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true'
            )
            return auth_url, state
        except Exception as e:
            logger.error(f"Error generating auth URL: {e}")
            return None, None
    
    def exchange_code_for_token(self, flow, code):
        """
        Exchange authorization code for access token
        
        Args:
            flow: OAuth flow object
            code: Authorization code from callback
            
        Returns:
            Credentials object or None
        """
        try:
            credentials = flow.run_local_server(port=8501, authorization_prompt='consent')
            return credentials
        except Exception as e:
            logger.error(f"Error exchanging code: {e}")
            return None
    
    def get_user_info(self, credentials):
        """
        Get authenticated user's email and profile info
        
        Args:
            credentials: OAuth credentials
            
        Returns:
            Dict with user info or None
        """
        try:
            from google.auth.transport.requests import Request
            import google.auth.transport.urllib3
            import urllib3
            
            credentials.refresh(Request())
            
            # Get user info from Google API
            user_info_service = 'https://www.googleapis.com/oauth2/v1/userinfo'
            headers = {'Authorization': f'Bearer {credentials.token}'}
            
            import requests
            response = requests.get(user_info_service, headers=headers)
            
            if response.status_code == 200:
                user_data = response.json()
                logger.info(f"User authenticated: {user_data.get('email')}")
                return user_data
            else:
                logger.error(f"Failed to get user info: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None
    
    def determine_role(self, email):
        """
        Determine user role based on email
        
        Args:
            email: User's email address
            
        Returns:
            'admin' or 'student'
        """
        if email in ADMIN_EMAIL_LIST:
            logger.info(f"User {email} identified as ADMIN")
            return 'admin'
        
        # Check email domain
        domain = email.split('@')[-1]
        if domain in ALLOWED_EMAIL_DOMAINS:
            logger.info(f"User {email} identified as STUDENT")
            return 'student'
        
        logger.warning(f"User {email} not authorized (domain {domain} not allowed)")
        return None
    
    def register_user(self, email, name, role):
        """
        Register or update user in database
        
        Args:
            email: User's email
            name: User's name
            role: User's role (admin/student)
            
        Returns:
            User data dict
        """
        try:
            users = safe_load_json(self.users_db)
            
            users[email] = {
                'email': email,
                'name': name,
                'role': role,
                'created_at': users.get(email, {}).get('created_at', 
                    __import__('datetime').datetime.now().isoformat()),
                'last_login': __import__('datetime').datetime.now().isoformat()
            }
            
            safe_save_json(self.users_db, users)
            logger.info(f"User registered: {email} as {role}")
            return users[email]
        except Exception as e:
            logger.error(f"Error registering user: {e}")
            return None
    
    def get_user(self, email):
        """Get user from database"""
        try:
            users = safe_load_json(self.users_db)
            return users.get(email)
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    def validate_email_domain(self, email):
        """Check if email domain is in allowed domains"""
        if not validate_email(email):
            return False
        
        domain = email.split('@')[-1]
        return domain in ALLOWED_EMAIL_DOMAINS or email in ADMIN_EMAIL_LIST


# Global instance
auth_manager = None

def get_auth_manager(credentials_file=None):
    """Get or create auth manager instance"""
    global auth_manager
    if auth_manager is None:
        auth_manager = GoogleAuthManager(credentials_file or SERVICE_ACCOUNT_FILE)
    return auth_manager
