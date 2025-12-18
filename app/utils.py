import random
import string
from sqlalchemy.orm import Session
from app.models import URL

def generate_short_code(length: int = 6) -> str:
    """Generate a random short code of specified length"""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def generate_unique_short_code(db: Session, max_attempts: int = 10) -> str:
    length = 6
    
    for attempt in range(max_attempts):
        short_code = generate_short_code(length)
        
        existing = db.query(URL).filter(URL.short_code == short_code).first()
        
        if not existing:
            return short_code
        
        if attempt > 0 and attempt % 5 == 0:
            length += 1
    
    return generate_short_code(8)

def is_custom_alias_available(db: Session, alias: str) -> bool:
    """Check if a custom alias is available"""
    existing = db.query(URL).filter(URL.short_code == alias).first()
    return existing is None