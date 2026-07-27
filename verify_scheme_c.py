#!/usr/bin/env python3
"""验证方案 C 的实施结果"""

import sys
import os
from pathlib import Path

def check_file_exists(filepath, required=True):
    if required:
        if os.path.exists(filepath):
            print(f"✅ {filepath}")
            return True
        else:
            print(f"❌ MISSING: {filepath}")
            return False
    else:
        if os.path.exists(filepath):
            print(f"⚠  Exists (optional): {filepath}")
            return True
        return True

def main():
    base = Path(__file__).parent.resolve()
    print(f"Working directory: {base}\n")

    # 检查外部 JS 文件
    print("=" * 60)
    print("Checking asset files...")
    print("=" * 60)

    files_to_check = [
        base / "learning_ext" / "assets" / "state_persist.js",
        base / "learning_ext" / "assets" / "markmap-init.js",
        base / "learning_ext" / "assets" / "word_lookup.js",
    ]

    all_ok = True
    for f in files_to_check:
        if not check_file_exists(str(f)):
            all_ok = False

    if not all_ok:
        print("\n❌ Some missing files!")
        sys.exit(1)

    # 检查 app.py 的 make() 方法引用了外部文件
    print("\n" + "=" * 60)
    print("Checking learning_ext/app.py for external file references...")
    print("=" * 60)

    app_py = base / "learning_ext" / "app.py"
    with open(app_py, 'r', encoding='utf-8') as f:
        app_content = f.read()

    checks = [
        ("_assets_dir = Path", "_assets_dir variable present"),
        ("Path(__file__).parent", "__file__.parent used"),
        ("markmap-init.js", "markmap-init.js referenced"),
        ("state_persist.js", "state_persist.js referenced"),
        ("read_text(encoding='utf-8')", "read_text() with utf-8"),
    ]

    for pattern, desc in checks:
        if pattern in app_content:
            print(f"✅ {desc}")
        else:
            print(f"❌ Missing: {desc}")
            all_ok = False

    if not all_ok:
        print("\n❌ Some checks failed!")
        sys.exit(1)

    # 尝试导入（不执行 make() 以避免网络请求等副作用）
    print("\n" + "=" * 60)
    print("Checking Python syntax of learning_ext/app.py...")
    print("=" * 60)

    try:
        import ast
        with open(app_py, 'r', encoding='utf-8') as f:
            ast.parse(f.read())
        print("✅ app.py syntax is valid")
    except SyntaxError as e:
        print(f"❌ Syntax error in app.py: {e}")
        all_ok = False

    if not all_ok:
        print("\n❌ Some checks failed!")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✅ All checks passed! Scheme C implementation verified.")
    print("=" * 60)

if __name__ == "__main__":
    main()
