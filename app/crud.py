from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.models import URL
from app.schemas import URLCreate
from app.utils import generate_unique_short_code, is_custom_alias_available
from typing import Optional

def create_shortened_url(db: Session, url_data: URLCreate) -> URL:
    #custom alias
    if url_data.custom_alias:
        if not is_custom_alias_available(db, url_data.custom_alias):
            raise ValueError(f"Custom alias '{url_data.custom_alias}' is already taken")
        short_code = url_data.custom_alias
        is_custom = True
    else:
        short_code = generate_unique_short_code(db)
        is_custom = False
    
    expires_at = None
    if url_data.expires_in_seconds:
        expires_at = datetime.utcnow() + timedelta(seconds=url_data.expires_in_seconds)
    
    db_url = URL(
        original_url=url_data.url,
        short_code=short_code,
        custom_alias=is_custom,
        expires_at=expires_at
    )
    
    db.add(db_url)
    db.commit()
    db.refresh(db_url)
    
    return db_url

def get_url_by_short_code(db: Session, short_code: str) -> Optional[URL]:
    url = db.query(URL).filter(URL.short_code == short_code).first()
    
    if not url:
        return None

    if url.expires_at and url.expires_at < datetime.utcnow():
        url.is_active = False
        db.commit()
        return None
    
    return url

def increment_access_count(db: Session, url: URL) -> None:
    """Increment the access count and update last accessed timestamp"""
    url.access_count += 1
    url.last_accessed = datetime.utcnow()
    db.commit()

def get_url_by_original(db: Session, original_url: str) -> Optional[URL]:
    """
    Find an existing active URL entry by original URL.
    This helps avoid duplicate entries.
    """
    return db.query(URL).filter(
        URL.original_url == original_url,
        URL.is_active == True
    ).first()