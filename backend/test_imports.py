#!/usr/bin/env python
"""后端模块完整性测试脚本"""

import sys
import os

# 确保 backend 目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("Testing module imports...")
print("=" * 60)

tests = [
    ("config", "from config import settings; print('OK')"),
    ("deps", "from deps import get_db, Base, engine; print('OK')"),
    ("models.LearningProject", "from models.learning_project import LearningProject; print('OK')"),
    ("models.KnowledgeNode", "from models.knowledge_node import KnowledgeNode; print('OK')"),
    ("r.projects", "from api.routers.projects import router; print('OK')"),
]

passed = 0
failed = 0

for name, code in tests:
    try:
        exec(code)
        print(f"[PASS] {name} passed")
        passed += 1
    except Exception as e:
        print(f"[FAIL] {name} failed: {e}")
        failed += 1

print("\n" + "=" * 60)
print(f"Results: {passed}/{len(tests)} passed, {failed} failed")
print("=" * 60)

if failed == 0:
    print("All modules imported successfully!")
else:
    print("Some errors encountered.")