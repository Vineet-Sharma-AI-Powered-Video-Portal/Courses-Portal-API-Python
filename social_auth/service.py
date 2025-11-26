import os
import httpx
from typing import Dict, Any, Optional
import logging
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

class GoogleAuthService:
    def __init__(self):
        self.client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
        self.redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://192.168.1.8:8000/api/v1/auth/google/callback")
        
        if not self.client_id or not self.client_secret:
            logger.warning("Google OAuth credentials not configured")

    def get_authorization_url(self, state: str) -> str:
        """Generate Google OAuth authorization URL"""
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "scope": "openid email profile",
            "redirect_uri": self.redirect_uri,
            "state": state,
            "access_type": "offline",
            "prompt": "consent"
        }
        
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def exchange_code_for_token(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access token"""
        try:
            async with httpx.AsyncClient() as client:
                # Get access token
                token_response = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "code": code,
                        "grant_type": "authorization_code",
                        "redirect_uri": self.redirect_uri
                    }
                )
                
                token_data = token_response.json()
                
                if token_response.status_code != 200:
                    logger.error(f"Token exchange failed: {token_data}")
                    return None

                # Get user info
                userinfo_response = await client.get(
                    "https://www.googleapis.com/oauth2/v3/userinfo",
                    headers={"Authorization": f"Bearer {token_data['access_token']}"}
                )
                
                userinfo = userinfo_response.json()
                
                if userinfo_response.status_code != 200:
                    logger.error(f"User info fetch failed: {userinfo}")
                    return None

                # Combine token and user info
                return {
                    "provider": "google",
                    "id": userinfo["sub"],
                    "email": userinfo["email"],
                    "name": userinfo.get("name", ""),
                    "first_name": userinfo.get("given_name", ""),
                    "last_name": userinfo.get("family_name", ""),
                    "picture": userinfo.get("picture", ""),
                    "locale": userinfo.get("locale", ""),
                    "access_token": token_data.get("access_token"),
                    "refresh_token": token_data.get("refresh_token"),
                    "id_token": token_data.get("id_token")
                }
                
        except Exception as e:
            logger.error(f"Error in Google OAuth flow: {e}")
            return None

class OpenIDAuthService:
    def __init__(self):
        # Can be extended for other OpenID providers
        self.providers = {
            "google": GoogleAuthService()
        }

    async def authenticate(self, provider: str, code: str) -> Optional[Dict[str, Any]]:
        """Authenticate with specified OpenID provider"""
        if provider not in self.providers:
            logger.error(f"Unsupported provider: {provider}")
            return None
            
        auth_service = self.providers[provider]
        return await auth_service.exchange_code_for_token(code)

    def get_authorization_url(self, provider: str, state: str) -> Optional[str]:
        """Get authorization URL for specified provider"""
        if provider not in self.providers:
            return None
            
        auth_service = self.providers[provider]
        return auth_service.get_authorization_url(state)