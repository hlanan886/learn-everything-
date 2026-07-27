"""学习 Agent 的启动入口。

替换 Kotaemon 默认的 app.py，使用 LearningApp 加载学习特化 Tab。
本地运行时通过 launcher.py 调用本文件。
"""

import os
import sys
from pathlib import Path

# 禁止写入 .pyc，确保每次启动都从最新源码加载（开发期关键）
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

# ============================================================
# 自动补丁: gradio-client 1.x + gradio 4.x 的兼容性问题
#
# gradio_client.utils._json_schema_to_python_type() 在解析某些
# Gradio 组件（如 Form）的 JSON schema 时，会收到非 dict 参数：
#   - items: []          (空列表)
#   - additionalProperties: True  (布尔值)
# 导致 APIInfoParseError("Cannot parse schema True") → HTTP 500 → 白屏。
#
# 此补丁在导入 gradio 之前拦截并安全处理这些 edge case。
# ============================================================
def _patch_gradio_client():
    """Patch gradio_client to handle non-dict schemas gracefully.

    The BUG: gradio-client's _json_schema_to_python_type() processes
    api_info schemas. When a schema has additionalProperties: True
    (valid JSON Schema 2020-12), it recursively calls get_type(True),
    which does "const" in True -> TypeError.

    This patch guards both get_type() and _json_schema_to_python_type()
    against non-dict inputs. It also patches the frontend JS.
    """
    try:
        import gradio_client.utils as gc_utils  # noqa: E402

        _orig_get_type = gc_utils.get_type

        def _safe_get_type(schema):
            if not isinstance(schema, dict):
                return ""
            return _orig_get_type(schema)

        gc_utils.get_type = _safe_get_type

        _orig_json_schema = gc_utils._json_schema_to_python_type

        def _safe_json_schema(schema, defs):
            if not isinstance(schema, dict):
                return "Any"
            return _orig_json_schema(schema, defs)

        gc_utils._json_schema_to_python_type = _safe_json_schema

        # Verify the patch
        test_result = gc_utils.json_schema_to_python_type({
            "properties": {
                "meta": {"type": "object", "additionalProperties": True}
            },
            "type": "object"
        })
        print(f"[learning_ext] gradio-client 补丁已应用 (schema 类型守卫)")


    except Exception as e:
        print(f"[learning_ext] gradio-client 补丁跳过 ({e})")


def _patch_gradio_config():
    """Patch Gradio BlocksConfig.get_config() to fix api_info schemas.

    Fixes the ROOT CAUSE of the browser 'new AsyncFunction' crash:
    api_info contains additionalProperties: true/false (boolean),
    which the frontend JS get_type() tries to iterate as a dict.
    We normalize booleans to {} before they reach the browser.
    """
    try:
        import gradio.blocks as blocks  # noqa: E402

        _orig_get_config = blocks.BlocksConfig.get_config

        def _fix_schema(obj):
            if isinstance(obj, dict):
                fixed = {}
                for k, v in obj.items():
                    if k == "additionalProperties" and v in (True, False):
                        fixed[k] = {}
                    elif isinstance(v, dict):
                        fixed[k] = _fix_schema(v)
                    elif isinstance(v, list):
                        fixed[k] = [
                            _fix_schema(item) if isinstance(item, (dict, list)) else item
                            for item in v
                        ]
                    else:
                        fixed[k] = v
                return fixed
            elif isinstance(obj, list):
                return [
                    _fix_schema(item) if isinstance(item, (dict, list)) else item
                    for item in obj
                ]
            return obj

        def _safe_get_config(self, renderable=None):
            config = _orig_get_config(self, renderable)
            for comp in config.get("components", []):
                if "api_info" in comp:
                    comp["api_info"] = _fix_schema(comp["api_info"])
            return config

        blocks.BlocksConfig.get_config = _safe_get_config
        print("[learning_ext] gradio_config api_info 规范化补丁已应用")

    except Exception as e:
        print(f"[learning_ext] gradio_config 补丁跳过 ({e})")


_patch_gradio_client()
_patch_gradio_config()

# Kotaemon 底座实例化 cohere/voyage 等 LLM 时会直接读 os.environ 校验 key，
# 本地若未配置这些服务，注入占位值避免启动崩溃 (实际不使用这些服务)
os.environ.setdefault("COHERE_API_KEY", "placeholder-key-1234567890")
os.environ.setdefault("VOYAGE_API_KEY", "placeholder-key-1234567890")
os.environ.setdefault("MISTRAL_API_KEY", "placeholder-key-1234567890")
os.environ.setdefault("GOOGLE_API_KEY", "placeholder-key-1234567890")

# 离线模式：避免启动时访问 huggingface.co 超时 (国内网络)；
# 需要下载模型时用户可手动设这两个变量为 0
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
# NLTK 数据路径：指向 llama_index 自带的 nltk_cache，避免联网下载 stopwords/punkt
import sys as _sys  # noqa: E402

_NLTK_CACHE = os.path.join(
    os.path.dirname(_sys.executable),
    "..",
    "Lib",
    "site-packages",
    "llama_index",
    "core",
    "_static",
    "nltk_cache",
)
_NLTK_CACHE = os.path.normpath(_NLTK_CACHE)
if os.path.isdir(_NLTK_CACHE):
    os.environ["NLTK_DATA"] = _NLTK_CACHE

# 确保 learning_ext 在 import 路径中
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

# Kotaemon 的 control.py 用 `import flowsettings`，要求 kotaemon 目录在 sys.path
_KOTAEMON_DIR = os.path.join(_HERE, "kotaemon")
sys.path.insert(0, _KOTAEMON_DIR)

from theflow.settings import settings as flowsettings  # noqa: E402

KH_APP_DATA_DIR = getattr(flowsettings, "KH_APP_DATA_DIR", ".")
KH_GRADIO_SHARE = getattr(flowsettings, "KH_GRADIO_SHARE", False)
GRADIO_TEMP_DIR = os.getenv("GRADIO_TEMP_DIR", None)
if GRADIO_TEMP_DIR is None:
    GRADIO_TEMP_DIR = os.path.join(str(KH_APP_DATA_DIR), "gradio_tmp")
    os.environ["GRADIO_TEMP_DIR"] = GRADIO_TEMP_DIR

from learning_ext.app import LearningApp  # noqa: E402


def _patch_gradio_template_for_learning_assets():
    """Insert learning_ext browser assets into Gradio's initial HTML template.

    Also patches gradio-client's get_type() to handle non-dict schemas,
    preventing "argument of type 'bool' is not iterable" errors caused by
    additionalProperties: true/false in api_info.
    """
    try:
        import gradio.routes as gradio_routes  # noqa: WPS433
        from jinja2 import ChoiceLoader, DictLoader  # noqa: WPS433

        script_path = "learning_ext/assets/word_lookup.js"
        word_lookup_js = Path(_HERE, script_path).read_text(encoding="utf-8")
        script_tag = f"<script>\n{word_lookup_js}\n</script>"

        # Frontend patch for gradio-client get_type() bug
        # When api_info contains additionalProperties: true/false (boolean),
        # the frontend get_type() crashes with "argument of type 'bool' is not iterable"
        _FRONTEND_PATCH_JS = r"""
<script>
(function(){
  var patched = false;
  function applyFix(){
    if(patched || typeof window.__gradio__svelte__internal === 'undefined') return;
    patched = true;
    try {
      var gc = window.__gradio__svelte__internal;
      if (gc && gc.get_type) {
        var origGet = gc.get_type;
        gc.get_type = function(schema){
          if (typeof schema !== 'object' || schema === null || Array.isArray(schema)) return '';
          return origGet(schema);
        };
        console.log('[learning_ext] gradio-client get_type patched');
      }
    } catch(e){}
  }
  // Wait for Svelte internals to be ready
  if (window.__gradio__svelte__internal) { applyFix(); }
  else {
    var checkInterval = setInterval(function(){
      if (window.__gradio__svelte__internal) { clearInterval(checkInterval); applyFix(); }
    }, 100);
    setTimeout(function(){ clearInterval(checkInterval); }, 15000);
  }
})();
</script>
"""

        template_root = Path(gradio_routes.STATIC_TEMPLATE_LIB)
        overrides = {}
        for template_name in ("frontend/index.html", "frontend/share.html"):
            source = (template_root / template_name).read_text(encoding="utf-8")
            # Insert both patches before </head>
            combined_patch = script_tag + "\n\t\t" + _FRONTEND_PATCH_JS.strip() + "\n\t\t"
            if '<script type="module" crossorigin src=' in source:
                source = source.replace(
                    '<script type="module" crossorigin src=',
                    combined_patch + '\n\t\t<script type="module" crossorigin src=',
                    1
                )
            elif "</head>" in source:
                source = source.replace("</head>", combined_patch + "\n\t</head>", 1)
            overrides[template_name] = source

        original_loader = gradio_routes.templates.env.loader
        gradio_routes.templates.env.loader = ChoiceLoader(
            [DictLoader(overrides), original_loader]
        )
        gradio_routes.templates.env.cache.clear()
    except Exception as e:
        print(f"[learning_ext] template patch failed: {e}")


_patch_gradio_template_for_learning_assets()

app = LearningApp()
demo = app.make()
server_name = os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1")
server_port = int(os.environ.get("GRADIO_SERVER_PORT", "7860"))

# 确保绝对路径
abs_allowed_paths = [
    os.path.join(_HERE, "kotaemon", "libs", "ktem", "ktem", "assets"),
    os.path.join(_HERE, "learning_ext", "assets"),
    os.path.abspath(GRADIO_TEMP_DIR),
]

try:
    demo.queue().launch(
        favicon_path=app._favicon,
        inbrowser=False,
        prevent_thread_lock=True,
        server_name=server_name,
        server_port=server_port,
        allowed_paths=abs_allowed_paths,
        share=KH_GRADIO_SHARE,
    )
except ValueError as e:
    # Windows 上 127.0.0.1 不可访问时的降级策略
    if "shareable link" in str(e):
        print("[warning] localhost 不可访问，切换到 0.0.0.0 + share=True")
        demo.queue().launch(
            favicon_path=app._favicon,
            inbrowser=False,
            prevent_thread_lock=True,
            server_name="0.0.0.0",
            server_port=server_port,
            allowed_paths=abs_allowed_paths,
            share=True,
        )
    else:
        raise

# Gradio 保持进程存活
try:
    import threading
    while True:
        threading.Event().wait(3600)  # sleep 1h, repeat
except KeyboardInterrupt:
    pass
