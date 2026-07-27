import sys
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# Use absolute import with path adjustment
try:
    from config import settings
except ImportError:
    # Fallback for when running as script
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from config import settings

# For SQLite, use plain sqlite driver (not aiosqlite) for sync operations
db_url = settings.DATABASE_URL
# Replace aiosqlite with plain sqlite for synchronous operations
if "+" in db_url and "aiosqlite" in db_url:
    # Convert sqlite+aiosqlite://... to sqlite://...
    db_url = "sqlite://" + db_url.split("aiosqlite://")[1] if db_url.startswith("sqlite+aiosqlite://") else "sqlite+aiosqlite://" + db_url.split("aiosqlite://")[1]
    # Actually simpler: just replace the whole dialect part
    import re
    db_url = re.sub(r'^[^:]+aiosqlite:', 'sqlite:', db_url)
print(f"Using synchronous SQLite DB: {db_url}", file=sys.stderr)

# 创建数据库引擎
engine = create_engine(
    db_url,
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 基类声明
Base = declarative_base()


def get_db() -> Session:
    """获取数据库会话依赖。

    Yields:
        Session: SQLAlchemy 数据库会话
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
