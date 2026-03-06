import sys
from pathlib import Path
import uvicorn

# Add src to Python path so 'app' module can be found
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    from app.core.config import settings
    
    uvicorn.run(
        "app.main:app", 
        host=settings.BACKEND_HOST, 
        port=settings.BACKEND_PORT, 
        reload=True
    )

