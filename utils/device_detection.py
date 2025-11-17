import re
from typing import Dict, Any
from fastapi import Request

class DeviceDetection:
    """Utility class for detecting device information from user agent"""
    
    @staticmethod
    def detect_device_info(request: Request) -> Dict[str, Any]:
        """Extract device information from request"""
        user_agent = request.headers.get("user-agent", "")
        x_forwarded_for = request.headers.get("x-forwarded-for")
        real_ip = request.headers.get("x-real-ip")
        
        # Get client IP
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(",")[0]
        elif real_ip:
            ip_address = real_ip
        else:
            ip_address = request.client.host if request.client else "unknown"
        
        # Detect platform
        platform = DeviceDetection._detect_platform(user_agent)
        
        # Detect browser
        browser = DeviceDetection._detect_browser(user_agent)
        
        # Detect device type
        device_type = DeviceDetection._detect_device_type(user_agent)
        
        return {
            "platform": platform,
            "browser": browser,
            "deviceType": device_type,
            "userAgent": user_agent,
            "ipAddress": ip_address,
            "isMobile": "mobile" in device_type.lower(),
            "isTablet": "tablet" in device_type.lower(),
            "isDesktop": "desktop" in device_type.lower()
        }
    
    @staticmethod
    def _detect_platform(user_agent: str) -> str:
        """Detect operating system/platform from user agent"""
        user_agent_lower = user_agent.lower()
        
        if "windows" in user_agent_lower:
            return "Windows"
        elif "mac os" in user_agent_lower or "macos" in user_agent_lower:
            return "macOS"
        elif "linux" in user_agent_lower:
            return "Linux"
        elif "android" in user_agent_lower:
            return "Android"
        elif "ios" in user_agent_lower or "iphone" in user_agent_lower or "ipad" in user_agent_lower:
            return "iOS"
        elif "chrome os" in user_agent_lower:
            return "Chrome OS"
        else:
            return "Unknown"
    
    @staticmethod
    def _detect_browser(user_agent: str) -> str:
        """Detect browser from user agent"""
        user_agent_lower = user_agent.lower()
        
        if "chrome" in user_agent_lower and "edg" not in user_agent_lower:
            return "Chrome"
        elif "firefox" in user_agent_lower:
            return "Firefox"
        elif "safari" in user_agent_lower and "chrome" not in user_agent_lower:
            return "Safari"
        elif "edg" in user_agent_lower:
            return "Edge"
        elif "opera" in user_agent_lower:
            return "Opera"
        else:
            return "Unknown"
    
    @staticmethod
    def _detect_device_type(user_agent: str) -> str:
        """Detect device type from user agent"""
        user_agent_lower = user_agent.lower()
        
        # Mobile detection
        mobile_patterns = [
            r'mobile', r'android', r'iphone', r'ipod', r'blackberry',
            r'webos', r'windows phone', r'samsung', r'lg', r'nexus'
        ]
        
        # Tablet detection  
        tablet_patterns = [
            r'ipad', r'tablet', r'kindle', r'silk', r'playbook'
        ]
        
        for pattern in mobile_patterns:
            if re.search(pattern, user_agent_lower):
                return "Mobile"
        
        for pattern in tablet_patterns:
            if re.search(pattern, user_agent_lower):
                return "Tablet"
        
        # If no mobile/tablet patterns found, assume desktop
        return "Desktop"