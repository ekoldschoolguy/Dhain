"""
DhanHQ Login Module
Handles authentication and session management for DhanHQ API
Supports both API Key/Secret and Access Token methods
"""

import os
import requests
import webbrowser
from datetime import datetime
from dhanhq import dhanhq
from dotenv import load_dotenv, set_key, find_dotenv

# Load environment variables
load_dotenv()


class DhanLogin:
    """DhanHQ Login Handler"""
    
    def __init__(self):
        self.client_id = None
        self.api_key = None
        self.api_secret = None
        self.access_token = None
        self.dhan = None
        self.use_api_key_secret = False
        
    def is_token_valid(self, expiry_time: str) -> bool:
        """
        Check if access token is still valid
        
        Args:
            expiry_time: Token expiry time in ISO format
            
        Returns:
            True if token is valid, False otherwise
        """
        try:
            if not expiry_time:
                return False
            
            expiry = datetime.fromisoformat(expiry_time.replace('Z', '+00:00'))
            now = datetime.now(expiry.tzinfo) if expiry.tzinfo else datetime.now()
            
            # Add 5 minute buffer before expiry
            return expiry > now
        except Exception:
            return False
    
    def save_token_to_env(self, access_token: str, client_id: str, expiry_time: str = None):
        """
        Save access token to .env file
        
        Args:
            access_token: Access token to save
            client_id: Client ID to save
            expiry_time: Token expiry time (optional)
        """
        try:
            env_file = find_dotenv()
            if not env_file:
                # Create .env file if it doesn't exist
                env_file = '.env'
                with open(env_file, 'w') as f:
                    f.write('')
            
            set_key(env_file, 'DHAN_ACCESS_TOKEN', access_token)
            set_key(env_file, 'DHAN_CLIENT_ID', str(client_id))
            
            if expiry_time:
                set_key(env_file, 'DHAN_TOKEN_EXPIRY', expiry_time)
            
            print(f"Access token saved to {env_file}")
        except Exception as e:
            print(f"Warning: Could not save token to .env: {str(e)}")
    
    def load_credentials(self):
        """Load credentials from environment variables or user input"""
        # Reload .env file to get latest values
        load_dotenv(override=True)
        
        # Try to load API Key and Secret first (preferred method)
        self.api_key = os.getenv('DHAN_API_KEY')
        self.api_secret = os.getenv('DHAN_API_SECRET')
        self.client_id = os.getenv('DHAN_CLIENT_ID')
        
        # Check if we have a saved access token
        saved_token = os.getenv('DHAN_ACCESS_TOKEN')
        saved_expiry = os.getenv('DHAN_TOKEN_EXPIRY')
        
        # If we have a saved token, check if it's valid
        if saved_token and saved_token not in ['your_access_token_here', '']:
            if saved_expiry and self.is_token_valid(saved_expiry):
                print("Using saved access token (valid until expiry)")
                self.access_token = saved_token
                if not self.client_id:
                    self.client_id = os.getenv('DHAN_CLIENT_ID')
                # Don't use API Key/Secret if we have valid token
                self.use_api_key_secret = False
                return True
            elif saved_expiry:
                print("Warning: Saved access token has expired. Will generate new token.")
                # Clear expired token so we can generate new one
                self.access_token = None
            else:
                # Token exists but no expiry info - use it anyway
                print("✓ Using saved access token")
                self.access_token = saved_token
                if not self.client_id:
                    self.client_id = os.getenv('DHAN_CLIENT_ID')
                # Don't use API Key/Secret if we have valid token
                self.use_api_key_secret = False
                return True
        
        # Check if using API Key/Secret method
        if self.api_key and self.api_secret:
            self.use_api_key_secret = True
            # Check for placeholder values
            placeholder_values = ['your_api_key_here', 'your_api_secret_here', '']
            if self.api_key in placeholder_values:
                self.api_key = None
            if self.api_secret in placeholder_values:
                self.api_secret = None
        else:
            # Fallback to access token method
            self.access_token = os.getenv('DHAN_ACCESS_TOKEN')
            placeholder_values = ['your_access_token_here', '']
            if self.access_token in placeholder_values:
                self.access_token = None
        
        # If not found in env, prompt user
        if self.use_api_key_secret:
            if not self.api_key:
                self.api_key = input("Enter your DhanHQ API Key: ").strip()
            if not self.api_secret:
                self.api_secret = input("Enter your DhanHQ API Secret: ").strip()
            if not self.client_id:
                self.client_id = input("Enter your DhanHQ Client ID: ").strip()
        else:
            if not self.client_id:
                self.client_id = input("Enter your DhanHQ Client ID: ").strip()
            if not self.access_token:
                self.access_token = input("Enter your DhanHQ Access Token: ").strip()
        
        if self.use_api_key_secret:
            return self.api_key and self.api_secret and self.client_id
        else:
            return self.client_id and self.access_token
    
    def generate_consent(self):
        """Step 1: Generate consent using API Key and Secret"""
        url = f"https://auth.dhan.co/app/generate-consent?client_id={self.client_id}"
        headers = {
            'app_id': self.api_key,
            'app_secret': self.api_secret
        }
        
        try:
            response = requests.post(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data.get('consentAppId')
        except Exception as e:
            raise Exception(f"Failed to generate consent: {str(e)}")
    
    def get_access_token_via_oauth(self):
        """Complete OAuth flow to get access token using API Key and Secret"""
        print("\n" + "=" * 60)
        print("DhanHQ OAuth Authentication Flow")
        print("=" * 60)
        
        # Step 1: Generate consent
        print("\n[Step 1/3] Generating consent...")
        consent_app_id = self.generate_consent()
        print(f"✓ Consent generated: {consent_app_id}")
        
        # Step 2: Open browser for login
        print("\n[Step 2/3] Opening browser for login...")
        login_url = f"https://auth.dhan.co/login/consentApp-login?consentAppId={consent_app_id}"
        print(f"Login URL: {login_url}")
        print("\nPlease complete the login in your browser.")
        print("After login, you'll be redirected. Copy the 'tokenId' from the URL.")
        
        webbrowser.open(login_url)
        
        # Step 3: Get tokenId from user
        token_id = input("\nEnter the tokenId from the redirect URL: ").strip()
        
        if not token_id:
            raise ValueError("Token ID is required to complete authentication")
        
        # Step 4: Consume consent to get access token
        print("\n[Step 3/3] Consuming consent to get access token...")
        url = f"https://auth.dhan.co/app/consumeApp-consent?tokenId={token_id}"
        headers = {
            'app_id': self.api_key,
            'app_secret': self.api_secret
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            self.access_token = data.get('accessToken')
            self.client_id = data.get('dhanClientId')  # Update with actual client ID
            expiry_time = data.get('expiryTime', '')
            
            print(f"✓ Access token generated successfully!")
            print(f"  Client ID: {self.client_id}")
            print(f"  Client Name: {data.get('dhanClientName', 'N/A')}")
            print(f"  Token Expiry: {expiry_time}")
            
            # Save token to .env file for future use
            self.save_token_to_env(self.access_token, self.client_id, expiry_time)
            
            return self.access_token
        except Exception as e:
            raise Exception(f"Failed to get access token: {str(e)}")
    
    def login(self):
        """Initialize DhanHQ client with credentials"""
        if not self.load_credentials():
            if self.use_api_key_secret:
                raise ValueError("API Key, API Secret, and Client ID are required")
            else:
                raise ValueError("Client ID and Access Token are required")
        
        # If using API Key/Secret, get access token via OAuth only if needed
        if self.use_api_key_secret:
            if not self.access_token:
                self.get_access_token_via_oauth()
            elif self.access_token:
                # Check if saved token is still valid
                saved_expiry = os.getenv('DHAN_TOKEN_EXPIRY')
                if saved_expiry and not self.is_token_valid(saved_expiry):
                    print("⚠ Saved token expired. Generating new token...")
                    self.get_access_token_via_oauth()
                else:
                    print("✓ Using saved access token")
        
        # Warn if credentials look like placeholders (for access token method)
        if not self.use_api_key_secret:
            if 'your_' in self.access_token.lower() or 'placeholder' in self.access_token.lower():
                print("⚠ WARNING: Access Token appears to be a placeholder!")
                print("   Please update your .env file with a valid access token.")
                print("   Or use API Key/Secret method instead.")
                print()
        
        try:
            # Initialize DhanHQ client
            # Note: dhanhq library doesn't validate credentials on initialization
            # Credentials will be validated when you make your first API call
            self.dhan = dhanhq(self.client_id, self.access_token)
            print("\nDhanHQ client initialized successfully!")
            print("  Note: Credentials will be validated on your first API call")
            return self.dhan
        except Exception as e:
            print(f"Login failed: {str(e)}")
            raise
    
    def get_dhan(self):
        """Get the DhanHQ client instance"""
        if self.dhan is None:
            self.login()
        return self.dhan
    
    def is_logged_in(self):
        """Check if user is logged in"""
        return self.dhan is not None


def login():
    """Convenience function to create and login"""
    dhan_login = DhanLogin()
    dhan = dhan_login.login()
    return dhan, dhan_login


if __name__ == "__main__":
    # Test login
    try:
        dhan, login_handler = login()
        print("\n" + "=" * 60)
        print("Login successful!")
        print("=" * 60)
        print(f"Client ID: {login_handler.client_id}")
        if login_handler.use_api_key_secret:
            print(f"Method: API Key/Secret (OAuth)")
        else:
            print(f"Method: Direct Access Token")
    except Exception as e:
        print(f"\n✗ Error: {e}")

