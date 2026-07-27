#!/usr/bin/env python3
"""FastAPI + Next.js 数据填充脚本 — 不依赖 Gradio！"""

from sqlmodel import Session, create_engine, select
from learning_ext.db.models import LearningProject, KnowledgeNode, Card, ReviewLog
from datetime import datetime, timedelta
import json

# 使用与 Kotaemon 共享的数据库
DB_PATH = "./kotaemon/ktem_app_data/user_data/sql.db"
ENGINE_STR = f"sqlite+aiosqlie:///{DB_PATH}"

print("=" * 60)
print("📊 开始填充测试数据...")
print(f"🗄  数据库路径: {DB_PATH}")
print("=" * 60)

try:
    engine = create_engine(ENGINE_STR, connect_options={"check_same_thread": False})
except Exception as e:
    print(f"❌ 数据库引擎创建失败: {e}")
    print("\n解决方案:")
    print("1. 确保 .env.config 中 DATABASE_URL 正确指向共享数据库")
    print("2. 首次运行前请先让 custom_app.py 初始化一次数据库表")
    print("3 或者手动执行 SQL 建表语句")
    raise

with Session(engine) as db:
    # ===== 1. 创建测试项目 =====
    project = LearningProject(
        user_id="default",
        title="Transformer 原理入门",
        topic="Transformer 架构与自注意力机制",
        background="有 Python 基础，了解基本神经网络",
        goal="能读懂 Attention Is All You Need 论文并实现简化版",
        weekly_hours=15.0,
        status="active",
        roadmap_json=json.dumps({
            "summary": "Transformer 学习路线",
            "stages": [
                {"stage": "base", "goal": "掌握自注意力基础"},
                {"stage": "strengthen", "goal": "理解多头注意力与位置编码"},
                {"stage": "sprint", "goal": "实现完整 Transformer 模型"}
            ],
            "nodes": [
                {"code": "1.1", "title": "序列到序列模型", "description": "了解 RNN/LSTM 在处理序列任务时的局限性", "stage": "base", "est_hours": 2.0, "difficulty": 2, "prerequisites": []},
                {"code": "1.2", "title": "自注意力机制", "description": "Query-Key-Value 计算与缩放点积注意力", "stage": "base", "est_hours": 3.0, "difficulty": 3, "prerequisites": ["1.1"]},
                {"code": "2.1", "title": "多头注意力", "description": "多个注意力头的并行计算与拼接", "stage": "strengthen", "est_hours": 4.0, "difficulty": 4, "prerequisites": ["1.2"]},
                {"code": "2.2", "title": "位置编码", "description": sinusoidal 或 learned 位置嵌入", "stage": "strengthen", "est_hours": 2.0, "difficulty": 3, "prerequisites": ["1.2"]},
                {"code": "3.1", "title": "Encoder-Decoder 结构", "description": Transformer 的整体架构与残差连接", "stage": "sprint", "est_hours": 3.0, "difficulty": 4, "prerequisites": ["1.2", "2.1", "2.2"]},
                {"code": "3.2", "title": "前馈网络与层归一化", "description": Position-wise Feed Forward Network", "stage": "sprint", "est_hours": 2.0, "difficulty": 3, "prerequisites": ["3.1"]},
            ]
        })
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    print(f"\n✅ 已创建项目 #{project.id}: '{project.title}'")

    # ===== 2. 为每个节点创建知识图谱节点 =====
    for node_data in project.roadmap_json.get("nodes", []):
        node = KnowledgeNode(
            project_id=project.id,
            code=node_data["code"],
            title=node_data["title"],
            description=node_data["description"],
            stage=node_data["stage"],
            est_hours=node_data["est_hours"],
            difficulty=node_data["difficulty"],
            mastery=0.0,
            status="pending",
        )
        db.add(node)
        db.commit()
        print(f"   ➤ 节点 [{node.code}] {node.title} (ID: {node.id})")

    # ===== 3. 为每个节点生成 2-3 张示例复习卡片 =====
    card_templates = [
        ("什么是自注意力机制的核心思想？", "自注意力通过计算 Query、Key、Value 之间的关系，捕捉序列中任意位置元素的依赖关系，不受距离限制。"),
        ("缩放点积注意力的公式是什么？", "Attention(Q, K, V) = softmax((QK^T) / √d_k)V，其中 d_k 是 Key 的维度，除以 √d_k 用于防止梯度消失。"),
        ("为什么 Transformer 需要位置编码？", "因为自注意力机制对输入顺序是不变的（permutation invariant），所以需要显式地加入位置信息来区分不同位置的词。"),
        ("多头注意力是如何工作的？", "多头注意力将 Q、K、V 分别投影到多个子空间，在每个子空间独立计算注意力，最后将所有头的结果拼接并通过线性变换输出。"),
        ("Transformer Encoder 的残差连接作用是什么？", "残差连接帮助梯度反向传播，缓解深层网络的梯度消失问题，同时也允许网络更容易学习恒等映射。"),
        ("Layer Normalization 在哪个位置应用？", "在 Transformer 的每一层中，Layer Norm 应用在子层的输出之后、残差连接之前（即 Pre-LN 配置）或之后（Post-LN）；目前主流使用 Pre-LN。"),
    ]

    for i, (front, back) in enumerate(card_templates):
        # 随机分配给某个节点
        node_ids = [2, 3, 4, 5, 6, 7]  # 前面创建的节点 ID
        node_id = node_ids[i % len(node_ids)]

        card = Card(
            user_id="default",
            project_id=project.id,
            node_id=node_id,
            front=front[:100],  # trunc if needed
            back=back[:200],
            card_type="basic" if i % 2 == 0 else "concept",
            stability=0.7 if i < 3 else 0.3,
            difficulty=2.5 if i < 3 else 3.5,
            state=1 if i < 3 else 0,  # 1=Learning, 0=new
            step=1 if i < 3 else 0,
            reps=0,
            last_review=datetime.utcnow() - timedelta(days=(i % 7)),
            next_review=datetime.utcnow() + timedelta(days=(i % 5) + 1),
            due_order=i,
            suspended=False,
        )
        db.add(card)
        if i % 3 == 0:  # Log every few cards
            db.commit()
            print(f"   ➤ 生成卡片 #{card.id} (节点 {node_id}): {front[:40]}...")
    db.commit()
    print(f"\n✅ 共生成 {len(card_templates)} 张复习卡片")

    # ===== 4. 生成一些复习历史日志 =====
    from fsns_review import RATING_GOOD, RATING_EASY
    try:
        from learning_ext.fsnsreview.service import review_card as _fsrs_review
        # 手动模拟几次复习记录
        for card_id in [1, 2]:  # 先生成的两张卡
            try:
                _fsrs_review(db, card_id, RATING_GOOD, "default")
                log = ReviewLog(
                    card_id=card_id,
                    user_id="default",
                    rating=RATING_GOOD,
                    state=1,
                    stability=0.8,
                    difficulty=2.8,
                )
                db.add(log)
                print(f"   ➤ 为卡片 #{card_id} 记录一次 Good 评分")
            except:
                pass  # 如果卡片还不存在就跳过
    except Exception as e:
        print(f"⚠️ 无法生成复习日志: {e}")

    print("\n" + "=" * 60)
    print("🎉 数据填充完成！")
    print(f"   • 项目数量: 1 (ID: {project.id})")
    print(f"   • 知识点数量: {len(project.roadmap_json.get('nodes', []))}")
    print(f"   • 卡片数量: {len(card_templates)}")
    print("\n下一步:")
    print("1. 启动 FastAPI: uvicorn backend.app:app --port 8000")
    print("2. 测试端点: GET http://127.0.0.1:8000/memories/due/1")
    print("3. 启动 Next.js: cd frontend && npm start")
    print("4. 访问: http://localhost:3000/review")
    print("=" * 60)

except Exception as e:
    print(f"\n❌ 数据填充失败: {e}")
    import traceback
    traceback.print_exc()
