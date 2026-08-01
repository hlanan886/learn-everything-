"""LLM 调用封装 (直连版)。

直接读取 kotaemon/.env 的 OpenAI 兼容配置，用 openai SDK 调用，
完全绕过 Kotaemon 的 llms manager，避免运行时更新和 PromptType 等 import 问题。

配置来源 (按优先级)：
    1. kotaemon/.env 文件 (由「⚡ 模型配置」页写入)
    2. 进程环境变量 (Kotaemon 启动时 decouple 已加载)
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Iterator, Optional

# .env 路径
_ENV_FILE = Path(__file__).resolve().parent.parent.parent / "kotaemon" / ".env"

# 配置缓存 (5 秒内复用，配置页保存后最多 5 秒生效)
_cache: dict = {"ts": 0.0, "data": {}}
_CACHE_TTL = 5.0

# 全局指标收集器 (可观测性)
_metrics = None


def _get_metrics():
    global _metrics
    if _metrics is None:
        from learning_ext.observability.metrics import MetricsCollector
        _metrics = MetricsCollector()
    return _metrics


def invalidate_cache() -> None:
    """强制清空配置缓存, 让 .env 改动立即生效。配置页保存后调用。"""
    _cache["data"] = {}
    _cache["ts"] = 0.0


def _parse_env_file() -> dict:
    """解析 .env 文件为 dict"""
    data: dict[str, str] = {}
    if not _ENV_FILE.exists():
        return data
    try:
        for line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip("\"'")
    except Exception:
        pass
    return data


def _load_config() -> dict:
    """加载 LLM 配置 (运行时配置 → 环境变量/.env，带缓存)

    配置来源优先级（高 → 低）：
        1. config_store 运行时配置（前端经 POST /api/config/llm 传入）
        2. backend.config.settings（根 .env）
        3. 进程环境变量 / 根目录 .env（兼容旧配置）
    """
    now = time.time()
    if now - _cache["ts"] < _CACHE_TTL and _cache["data"]:
        return _cache["data"]

    # 1. 运行时配置（最高优先级，前端传入）
    try:
        from learning_ext.config_store import get_config
        runtime = get_config()
    except Exception:
        runtime = {}

    # 2. 后端 settings（根 .env）
    try:
        from backend.config import settings
        settings_api_key = settings.openai_api_key or ""
        settings_model = settings.llm_model_name or ""
    except Exception:
        settings_api_key = ""
        settings_model = ""

    # 3. 兼容：kotaemon/.env（若存在）+ 进程环境变量
    file_cfg = _parse_env_file()
    env_api_key = file_cfg.get("OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    env_base_url = (
        file_cfg.get("OPENAI_API_BASE")
        or os.environ.get("OPENAI_API_BASE", "")
    )
    env_chat_model = (
        file_cfg.get("OPENAI_CHAT_MODEL")
        or os.environ.get("OPENAI_CHAT_MODEL", "")
    )
    env_embed_model = (
        file_cfg.get("OPENAI_EMBEDDINGS_MODEL")
        or os.environ.get("OPENAI_EMBEDDINGS_MODEL", "")
    )

    def _first(*candidates) -> str:
        """返回第一个非空候选值."""
        for c in candidates:
            if c:
                return c
        return ""

    cfg = {
        # api_key：运行时配置 → 后端 settings → 环境/.env
        "api_key": _first(runtime.get("api_key"), settings_api_key, env_api_key),
        # base_url：运行时配置 → 环境/.env → OpenAI 默认
        "base_url": _first(runtime.get("base_url"), env_base_url, "https://api.openai.com/v1"),
        # chat_model：运行时配置 → 后端 settings → 环境/.env → gpt-4o-mini
        "chat_model": _first(
            runtime.get("chat_model"), settings_model, env_chat_model, "gpt-4o-mini"
        ),
        # embed_model：运行时配置 → 环境/.env
        "embed_model": _first(runtime.get("embed_model"), env_embed_model),
    }
    # 过滤占位符
    if "请在UI" in cfg["api_key"] or "YOUR" in cfg["api_key"]:
        cfg["api_key"] = ""
    _cache["data"] = cfg
    _cache["ts"] = now
    return cfg


def _get_client():
    """构造 openai 客户端"""
    from openai import OpenAI

    cfg = _load_config()
    if not cfg["api_key"]:
        raise RuntimeError(
            "未配置 API Key。请到「⚡ 模型配置」Tab 填入 API Key 并保存。"
        )
    # timeout: 连接 10s, 读取 120s (LLM 生成可能慢)
    return OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"], timeout=120.0), cfg


def chat(
    prompt: str,
    *,
    system: Optional[str] = None,
    model_name: Optional[str] = None,
    temperature: float = 0.3,
    stream: bool = False,
    max_tokens: Optional[int] = None,
    retries: int = 2,
) -> str | Iterator[str]:
    """单轮对话 (带超时 + 自动重试)。"""
    import logging
    import time

    log = logging.getLogger("learning_ext.llm")

    # 安全护栏：输入过滤 + 限流（失败不阻塞主流程，但记录日志便于排查）
    try:
        from learning_ext.safety.filters import RateLimiter, sanitize_input
        prompt = sanitize_input(prompt)
        limiter = RateLimiter(max_requests=60, window_seconds=60)
        if not limiter.allow():
            raise RuntimeError(
                "调用过于频繁 (超过 60 次/分钟)，请稍后再试。"
            )
    except RuntimeError:
        raise  # 限流拒绝是明确错误，需抛出
    except Exception as e:
        log.warning("安全层初始化失败（不阻塞主流程）: %s", e)

    start = time.time()
    success = False
    last_err = None

    try:
        client, cfg = _get_client()
        model = model_name or cfg["chat_model"]
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        if stream:
            resp = client.chat.completions.create(stream=True, **kwargs)
            return _stream_iter(resp)

        # 非流式: 带重试
        for attempt in range(retries + 1):
            try:
                resp = client.chat.completions.create(**kwargs)
                content = resp.choices[0].message.content or ""
                if not content.strip():
                    raise RuntimeError(
                        f"模型 `{model}` 返回了空回复。可能是模型名错误或内容被过滤。"
                        f"请到「⚡ 模型配置」检查模型名 (DeepSeek 应为 deepseek-chat)。"
                    )
                success = True
                # 输出验证：空/过短内容降级为提示（validate_output）
                from learning_ext.safety.filters import validate_output
                return validate_output(content)
            except RuntimeError:
                raise  # 空回复不重试, 直接抛
            except Exception as e:
                last_err = e
                err_type = type(e).__name__
                # 限流/超时/连接错误 才重试; 鉴权错误不重试
                retryable = any(
                    kw in err_type.lower() or kw in str(e).lower()
                    for kw in (
                        "timeout",
                        "connection",
                        "ratelimit",
                        "temp",
                        "unavailable",
                        "overloaded",
                    )
                )
                if not retryable or attempt == retries:
                    # 上下文/输出长度超限类错误：给出明确中文可操作提示
                    _err_str = str(e).lower()
                    if any(
                        kw in _err_str
                        for kw in ("context_length", "max_tokens", "token limit",
                                   "maximum context", "input is too long",
                                   "too many tokens", "length")
                    ):
                        raise RuntimeError(
                            "当前模型上下文/输出长度不足，无法一次生成完整内容。"
                            "请到「⚡ 模型配置」切换支持更长上下文的模型，"
                            "或在设置中调低生成长度。"
                        ) from e
                    raise
                wait = 2**attempt  # 1s, 2s, 4s
                log.warning(
                    f"LLM 调用失败 ({err_type}), {wait}s 后重试 ({attempt + 1}/{retries}): {e}"
                )
                time.sleep(wait)
    finally:
        duration = time.time() - start
        # 记录指标 (可观测性)
        try:
            m = _get_metrics()
            m.record_llm_call(duration, success, error=str(last_err) if last_err else "")
        except Exception:
            pass

    raise RuntimeError(f"LLM 调用重试 {retries} 次仍失败: {last_err}")


def _stream_iter(resp) -> Iterator[str]:
    for chunk in resp:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def chat_json(
    prompt: str,
    *,
    system: Optional[str] = None,
    model_name: Optional[str] = None,
) -> dict | list:
    """要求 LLM 返回 JSON 并解析 (容错提取)。

    自动剥离 markdown ```json 代码块标记。
    Returns:
        解析后的 dict 或 list
    """
    raw = chat(prompt, system=system, model_name=model_name, temperature=0.1)
    # 剥 markdown 代码块
    cleaned = re.sub(r"```(?:json)?\s*", "", raw)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    # 尝试直接解析
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # 容错：提取首个 JSON 块 (支持 {} 和 [])
    for pattern in [r"\{[\s\S]*\}", r"\[[\s\S]*\]"]:
        match = re.search(pattern, cleaned)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                continue
    raise ValueError(
        f"LLM 未返回有效 JSON。模型: {_load_config()['chat_model']}\n"
        f"原始回复前 500 字: {raw[:500]}"
    )


def get_llm(model_name: Optional[str] = None):
    """兼容接口：返回一个简单的可调用对象 (带 .invoke/.stream)。

    供少量仍按 Kotaemon 风格调用的代码使用。
    """

    class _LLMWrapper:
        def __init__(self, model: str):
            self.model = model

        def invoke(self, prompt: str, *, system: Optional[str] = None) -> str:
            return chat(prompt, system=system, model_name=self.model)

        def stream(self, prompt: str, *, system: Optional[str] = None):
            return chat(prompt, system=system, model_name=self.model, stream=True)

        def __call__(self, prompt: str, *, system: Optional[str] = None) -> str:
            return chat(prompt, system=system, model_name=self.model)

    return _LLMWrapper(model_name or _load_config()["chat_model"])
