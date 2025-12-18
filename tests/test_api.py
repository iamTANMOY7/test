import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db

# Create database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_database():
    """Create and drop tables for each test"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_root_endpoint():
    """Test the root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_shorten_url_success():
    """Test successful URL shortening"""
    response = client.post(
        "/shorten",
        json={"url": "https://www.example.com/very/long/url/path"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "short_code" in data
    assert "short_url" in data
    assert data["original_url"] == "https://www.example.com/very/long/url/path"
    assert len(data["short_code"]) >= 6

def test_shorten_url_with_custom_alias():
    """Test URL shortening with custom alias"""
    response = client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/test",
            "custom_alias": "myalias"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["short_code"] == "myalias"

def test_custom_alias_already_taken():
    client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/first",
            "custom_alias": "testalias"
        }
    )
    
    response = client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/second",
            "custom_alias": "testalias"
        }
    )
    assert response.status_code == 400
    assert "already taken" in response.json()["detail"]

def test_invalid_url():
    response = client.post(
        "/shorten",
        json={"url": "www.example.com"}
    )
    assert response.status_code == 422
    
    # URL too short
    response = client.post(
        "/shorten",
        json={"url": "http://a"}
    )
    assert response.status_code == 422

def test_redirect_to_original_url():
    create_response = client.post(
        "/shorten",
        json={"url": "https://www.example.com/test"}
    )
    short_code = create_response.json()["short_code"]
    
    redirect_response = client.get(f"/{short_code}", follow_redirects=False)
    assert redirect_response.status_code == 307
    assert redirect_response.headers["location"] == "https://www.example.com/test"

def test_redirect_nonexistent_code():
    """Test redirect with non-existent short code"""
    response = client.get("/nonexistent")
    assert response.status_code == 404

def test_url_stats():
    create_response = client.post(
        "/shorten",
        json={"url": "https://www.example.com/stats"}
    )
    short_code = create_response.json()["short_code"]
    
    client.get(f"/{short_code}", follow_redirects=False)
    client.get(f"/{short_code}", follow_redirects=False)
    
    stats_response = client.get(f"/stats/{short_code}")
    assert stats_response.status_code == 200
    stats = stats_response.json()
    assert stats["access_count"] == 2
    assert stats["short_code"] == short_code
    assert stats["is_active"] == True

def test_url_with_expiration():
    """Test URL with expiration time"""
    response = client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/expire",
            "expires_in_seconds": 3600  # 1 hour
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["expires_at"] is not None

def test_duplicate_url_returns_existing():
    """Test that duplicate URLs return existing shortened URL"""
    url = "https://www.example.com/duplicate"
    
    response1 = client.post("/shorten", json={"url": url})
    short_code1 = response1.json()["short_code"]

    response2 = client.post("/shorten", json={"url": url})
    short_code2 = response2.json()["short_code"]

    assert short_code1 == short_code2

def test_custom_alias_validation():
    """Test custom alias validation"""
    response = client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/test",
            "custom_alias": "abc"
        }
    )
    assert response.status_code == 422
    
    # Invalid characters
    response = client.post(
        "/shorten",
        json={
            "url": "https://www.example.com/test",
            "custom_alias": "test alias"  # contains space
        }
    )
    assert response.status_code == 422