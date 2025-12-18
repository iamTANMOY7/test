from pydantic import BaseModel, HttpUrl, Field, field_validator
from datetime import datetime
from typing import Optional

class URLCreate(BaseModel):
    url: str = Field(..., description="The long URL to shorten")
    custom_alias: Optional[str] = Field(None, min_length=4, max_length=20, description="Custom alias for the shortened URL")
    expires_in_seconds: Optional[int] = Field(None, gt=0, description="Expiration time in seconds")
    
    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        
        if not v:
            raise ValueError("URL cannot be empty")
        
        if not v.startswith(('http://', 'https://')):
            raise ValueError("URL must start with http:// or https://")
        
        if len(v) < 10:
            raise ValueError("URL seems too short to be valid")

        scheme_end = v.find('://') + 3
        if '.' not in v[scheme_end:]:
            raise ValueError("URL must contain a domain with at least one dot")
        
        return v
    
    @field_validator('custom_alias')
    @classmethod
    def validate_custom_alias(cls, v: Optional[str]) -> Optional[str]:
        """Validate custom alias format"""
        if v is None:
            return v
        
        v = v.strip()
        
        if not all(c.isalnum() or c in '-_' for c in v):
            raise ValueError("Custom alias can only contain letters, numbers, hyphens, and underscores")
        
        return v

class URLResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    
    model_config = {
        "from_attributes": True
    }

class URLStats(BaseModel):
    short_code: str
    original_url: str
    created_at: datetime
    access_count: int
    last_accessed: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool
    
    model_config = {
        "from_attributes": True
    }