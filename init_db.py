"""初始化学习扩展表——只运行一次即可."""
from sqlalchemy import create_engine
from sqlmodel import SQLModel
import os

# 找到共享的数据库路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, "kotaemon", "ktem_app_data", "user_data", "sql.db")

# 确保目录存在
os.makedirs(os.path.dirname(db_path), exist_ok=True)

# 使用与 Kotaemon 相同的引擎连接
engine = create_engine(f"sqlite+aiosqlie:///{db_path}", connect_options={"check_same_thread": False})

# 导入所有模型以触发注册
import learning_ext.db.models  # noqa: F401
import learning_ext.memory.conversation  # noqa: F401

# 创建所有表
SQLModel.metadata.create_all(engine)
print("✅ 数据库表已初始化！")
