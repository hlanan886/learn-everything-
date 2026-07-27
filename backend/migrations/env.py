import logging
import os
import sys

# 添加 backend 目录到 Python 路径，以便导入 models 和 config
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(CURRENT_DIR, "..")
sys.path.insert(0, BACKEND_DIR)

from alembic import context
from sqlalchemy import engine_from_config, pool

# 导入模型以确保它们的元数据被注册
from models import Base  # 引入 DeclarativeBase 的 metadata

# 获取 Alembic 配置的目标元数据
target_metadata = Base.metadata

def run_migrations_offline():
    """在离线模式下运行迁移"""
    config = context.config

    # 读取 alembic.ini 中的设置
    config_section = config.get_section(config.config_ini_section)
    database_url = config_section.get("sqlalchemy.url")
    if not database_url:
        # 从环境变量或 config 读取 DATABASE_URL
        from backend.config import settings
        database_url = settings.DATABASE_URL
        config_section["sqlalchemy.url"] = database_url
        config.set_section(config_section)

    config.set_option("target_metadata", str(target_metadata), True)

    with engine_from_config(
        config_section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        pool_pre_ping=True,
    ) as engine:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                literal_binds=True,
                dialect_name="sqlite",
                process_revision_directives=None,
            )
            with context.begin_transaction():
                context.run_migrations()


def run_migrations_online():
    """以在线模式运行迁移（连接到真实数据库）"""
    connectable = context.attributes.get("connectable")

    if connectable is None:
        # 从配置中创建引擎
        from sqlalchemy import create_engine
        config = context.config
        database_url = config.get_main_option("sqlalchemy.url")
        if not database_url:
            from backend.config import settings
            database_url = settings.DATABASE_URL
        connectable = create_engine(database_url, pool_pre_ping=True)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            dialect_name="sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
