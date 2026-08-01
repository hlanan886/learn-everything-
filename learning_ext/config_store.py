"""运行时 LLM 配置存储。

前端通过 POST /api/config/llm 把 API Key / 模型 / base_url 传到后端，
这里保存到模块级 dict（进程生命周期内），并落盘到 backend/llm_config.json，
避免后端进程重启后配置丢失。

配置读取优先级（见 learning_ext.llm.client._load_config）：
    1. 本模块运行时配置（前端传入）
    2. backend.config.settings（.env）
    3. 环境变量 / 根 .env
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# 落盘文件路径（与 backend 同级，固定绝对路径）
_DEFAULT_PERSIST_PATH = Path(__file__).resolve().parent.parent / "llm_config.json"

_persist_path: Path = Path(os.getenv("LLM_CONFIG_FILE", str(_DEFAULT_PERSIST_PATH)))

# 运行时配置（前端传入的为准）
_config: dict = {
    "api_key": "",
    "base_url": "",
    "chat_model": "",
    "embed_model": "",
}


def _load_from_disk() -> None:
    """后端启动时从磁盘加载已保存的配置。"""
    try:
        if _persist_path.exists():
            data = json.loads(_persist_path.read_text(encoding="utf-8"))
            for key in _config:
                if data.get(key):
                    _config[key] = data[key]
            logger.info("[config_store] 已从磁盘加载 LLM 配置 (%s)", _persist_path)
    except Exception as e:
        logger.warning("[config_store] 加载磁盘配置失败: %s", e)


def _save_to_disk() -> None:
    """把当前配置落盘。"""
    try:
        _persist_path.write_text(
            json.dumps(_config, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception as e:
        logger.warning("[config_store] 保存配置到磁盘失败: %s", e)


def get_config() -> dict:
    """返回当前运行时配置。"""
    return dict(_config)


def get(key: str) -> Optional[str]:
    """读取单个配置项，空串视为未配置。"""
    val = _config.get(key, "")
    return val if val else None


def set_config(cfg: dict) -> dict:
    """更新配置（空串/None 表示清除该项），返回更新后的配置。"""
    for key in _config:
        if key in cfg:
            _config[key] = str(cfg[key] or "")
    _save_to_disk()
    return dict(_config)


def invalidate() -> None:
    """清空运行时配置（前端点"清除"时调用）。"""
    for key in _config:
        _config[key] = ""
    # 清空时也删掉磁盘缓存
    try:
        if _persist_path.exists():
            _persist_path.unlink()
    except Exception:
        pass
    logger.info("[config_store] 已清空 LLM 运行时配置")


# 模块加载时从磁盘恢复（幂等）
_load_from_disk()
