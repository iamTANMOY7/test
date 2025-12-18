from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import engine, get_db, Base
from app.schemas import URLCreate, URLResponse, URLStats
from app.crud import (
    create_shortened_url, 
    get_url_by_short_code, 
    increment_access_count,
    get_url_by_original
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="URL Shortener API",
    description="A simple and efficient URL shortening service",
    version="1.0.0"
)

def get_base_url(request: Request) -> str:
    """Get the base URL from the request"""
    return f"{request.url.scheme}://{request.url.netloc}"

@app.post("/shorten", response_model=URLResponse, tags=["URL Shortening"])
def shorten_url(
    url_data: URLCreate,
    request: Request,
    db: Session = Depends(get_db)
):

    try:
        if not url_data.custom_alias:
            existing_url = get_url_by_original(db, url_data.url)
            if existing_url and not existing_url.expires_at:
                # Return existing shortened URL
                base_url = get_base_url(request)
                return URLResponse(
                    short_code=existing_url.short_code,
                    short_url=f"{base_url}/{existing_url.short_code}",
                    original_url=existing_url.original_url,
                    created_at=existing_url.created_at,
                    expires_at=existing_url.expires_at
                )
        
        db_url = create_shortened_url(db, url_data)
        
        base_url = get_base_url(request)
        return URLResponse(
            short_code=db_url.short_code,
            short_url=f"{base_url}/{db_url.short_code}",
            original_url=db_url.original_url,
            created_at=db_url.created_at,
            expires_at=db_url.expires_at
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/{short_code}", tags=["URL Redirection"])
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    url = get_url_by_short_code(db, short_code)
    
    if not url:
        raise HTTPException(
            status_code=404, 
            detail="URL not found or has expired"
        )
    
    increment_access_count(db, url)
    
    return RedirectResponse(url=url.original_url, status_code=307)

@app.get("/stats/{short_code}", response_model=URLStats, tags=["Statistics"])
def get_url_stats(short_code: str, db: Session = Depends(get_db)):
    url = get_url_by_short_code(db, short_code)
    
    if not url:
        raise HTTPException(
            status_code=404,
            detail="URL not found"
        )
    
    return URLStats(
        short_code=url.short_code,
        original_url=url.original_url,
        created_at=url.created_at,
        access_count=url.access_count,
        last_accessed=url.last_accessed,
        expires_at=url.expires_at,
        is_active=url.is_active
    )
