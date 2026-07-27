"""后端 services 模块导出接口。

供 api/routers 层统一导入使用。
"""

from . import study_service
# from . import review_service  # ⚠️ 待合并到 fsns_service，暂注释
# from . import dashboard_service  # ⚠️ 文件编码损坏，暂注释
from . import quiz_service
from . import errorbook_service
from . import llm_service
from . import fsns_service
# from . import chat_service  # TEMPORARILY DISABLED - import errors

__all__ = [
    "study_service",
    # "review_service",  # 待合并
    # "dashboard_service",  # 待修复
    "quiz_service",
    "errorbook_service",
    "llm_service",
    "fsns_service",
    "chat_service",
]
