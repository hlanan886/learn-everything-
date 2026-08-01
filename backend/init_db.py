"""初始化后端数据库表——只运行一次即可.

此脚本为 LearnEverything FastAPI 后端创建 SQLite 数据库表。
它基于 learning_ext.db.models 中的领域模型。
"""

import os
import sys

# 将项目根目录加入 Python 路径，确保能导入 backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

try:
    from backend.config import settings
    database_url = settings.database_url or "sqlite:///D:/learn-everything-main/test_database.db"
    print(f"📍 从 config 获取数据库地址: {database_url}")
except Exception as e:
    print(f"⚠️ 无法从 config 加载: {e}, 使用默认值")
    database_url = "sqlite:///D:/learn-everything-main/test_database.db"

# 确保向量数据库目录存在（如果配置了）
try:
    vector_db_path = getattr(settings, 'vector_db_path', "./chroma_db")
    os.makedirs(vector_db_path, exist_ok=True)
except Exception:
    pass

from sqlalchemy import create_engine
from sqlmodel import SQLModel

# 创建引擎（SQLite，连接参数兼容单线程访问）
engine = create_engine(database_url, connect_args={"check_same_thread": False})

# 导入所有模型以触发注册（learning_ext 中的模型会注册到 metadata）
try:
    import learning_ext.db.models  # noqa: F401
    print("✅ 已导入 learning_ext.db.models")
except ImportError as e:
    print(f"⚠️ 警告: 无法导入 learning_ext.db.models: {e}")

# 创建所有表
SQLModel.metadata.create_all(engine)
print(f"✅ 数据库表已初始化成功!")
print(f"   数据库地址: {database_url}")
