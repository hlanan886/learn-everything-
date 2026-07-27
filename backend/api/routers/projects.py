"""Project CRUD API routes with full business logic integration.

All routes properly call service layer functions and return pure JSON data.
No Gradio components in the response.
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
import logging

from sqlalchemy import select

from backend.deps import get_db
from backend.services import study_service, review_service
from backend.schemas import project, node

router = APIRouter(
    prefix="/projects",
    tags=["projects"],
    responses={404: {"description": "Not found"}},
)

logger = logging.getLogger(__name__)


# ============================================================================
# GET /projects - 获取项目列表
# ============================================================================

@router.get("/", response_model=project.LearningProjectsResponse)
async def list_projects(
    db: Session = Depends(get_db),
    user_id: str = "default",
    limit: int = 50,
) -> project.LearningProjectsResponse:
    """获取用户的学习项目列表（带进度统计）."""
    try:
        from ..models.learning_project import LearningProject

        stmt = (
            select(LearningProject)
            .where(LearningProject.user_id == user_id)
            .order_by(LearningProject.id.desc())
            .limit(limit)
        )
        projects = db.exec(stmt).all()

        projects_with_progress = []
        for p in projects:
            try:
                from ..models.knowledge_node import KnowledgeNode
                nodes = db.exec(
                    select(KnowledgeNode).where(KnowledgeNode.project_id == p.id)
                ).all()

                total = len(nodes)
                done = sum(1 for n in nodes if n.status == "mastered")
                pct = round(done / total * 100, 1) if total > 0 else 0.0

                projects_with_progress.append({
                    "id": p.id,
                    "user_id": p.user_id,
                    "title": p.title,
                    "topic": p.topic,
                    "background": p.background,
                    "goal": p.goal,
                    "weekly_hours": p.weekly_hours,
                    "status": p.status,
                    "created_at": p.created_at.isoformat() if p.created_at else None,
                    "progress": {
                        "total": total,
                        "done": done,
                        "pct": pct,
                    }
                })
            except Exception as e:
                logger.warning(f"进度计算失败 for project {p.id}: {e}")
                projects_with_progress.append({
                    "id": p.id,
                    "user_id": p.user_id,
                    "title": p.title,
                    "topic": p.topic,
                    "status": p.status,
                    "progress": {"total": 0, "done": 0, "pct": 0.0}
                })

        return {"projects": projects_with_progress}
    except Exception as e:
        logger.exception(f"获取项目列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取项目列表失败: {str(e)}")


# ============================================================================
# GET /projects/{id} - 获取单个项目详情
# ============================================================================

@router.get("/{project_id}", response_model=project.LearningProjectDetail)
async def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.LearningProjectDetail:
    """获取单个项目的详细信息（含路线图和进度）."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)

        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        # 加载路线图
        roadmap = study_service.load_roadmap_wrapper(db, project_id)

        # 计算进度
        from ..models.knowledge_node import KnowledgeNode
        nodes = db.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all()
        total = len(nodes)
        mastered = sum(1 for n in nodes if n.status == "mastered")
        learning = sum(1 for n in nodes if n.status == "learning")
        pending = sum(1 for n in nodes if n.status == "pending")
        weak = sum(1 for n in nodes if n.status == "weak")
        skipped = sum(1 for n in nodes if n.status == "skipped")
        pct = round(mastered / total * 100, 1) if total > 0 else 0.0

        # 获取 FSRS 复习统计
        try:
            fsrs_stats = review_service.get_review_stats(db, user_id=user_id, project_id=project_id)
        except Exception:
            fsrs_stats = {"due_count": 0, "total_cards": 0, "new_cards": 0}

        return {
            "id": proj.id,
            "user_id": proj.user_id,
            "title": proj.title,
            "topic": proj.topic,
            "background": proj.background,
            "goal": proj.goal,
            "weekly_hours": proj.weekly_hours,
            "status": proj.status,
            "roadmap": roadmap,
            "progress": {
                "total": total,
                "mastered": mastered,
                "learning": learning,
                "pending": pending,
                "weak": weak,
                "skipped": skipped,
                "pct": pct,
            },
            "fsrs_stats": fsrs_stats,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"获取项目详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取项目详情失败: {str(e)}")


# ============================================================================
# POST /projects - 创建新项目（从生成的路线保存）
# ============================================================================

@router.post("/", response_model=project.LearningProjectDetail)
async def create_project_from_roadmap(
    request: project.ProjectCreateWithRoadmap,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.LearningProjectDetail:
    """创建新项目并保存路线."""
    try:
        # 保存项目和节点
        project_obj = study_service.save_project_with_roadmap(
            db=db,
            user_id=user_id,
            topic=request.topic,
            background=request.background or "",
            goal=request.goal or "",
            weekly_hours=request.weekly_hours,
            roadmap=request.roadmap,
            title=request.title,
        )

        project_id = project_obj["id"]

        # 生成环境配置清单
        env_md = study_service.generate_env_checklist(request.topic, request.background or "")
        study_service.save_env_tasks(db, project_id, env_md)

        return {
            "id": project_id,
            "user_id": user_id,
            "title": project_obj["title"],
            "topic": project_obj["topic"],
            "background": request.background,
            "goal": request.goal,
            "weekly_hours": request.weekly_hours,
            "status": "active",
            "roadmap": request.roadmap,
            "progress": {"total": len(request.roadmap.get("nodes", [])), "done": 0, "pct": 0.0},
            "message": f"✅ 项目 #{project_id} '{project_obj['title']}' 已创建！",
        }
    except Exception as e:
        logger.exception(f"创建项目失败: {e}")
        raise HTTPException(status_code=500, detail=f"项目创建失败: {str(e)}")


# ============================================================================
# PUT /projects/{id} - 更新项目信息
# ============================================================================

@router.put("/{project_id}", response_model=project.LearningProjectDetail)
async def update_project_info(
    project_id: int,
    request: project.ProjectUpdate,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.LearningProjectDetail:
    """更新项目基本信息."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        if request.title is not None:
            proj.title = request.title
        if request.background is not None:
            proj.background = request.background
        if request.goal is not None:
            proj.goal = request.goal
        if request.weekly_hours is not None:
            proj.weekly_hours = request.weekly_hours
        if request.status is not None:
            proj.status = request.status

        db.commit()
        db.refresh(proj)
        return get_project(project_id, db, user_id)
    except Exception as e:
        logger.exception(f"更新项目失败: {e})")
        raise HTTPException(status_code=500, detail=f"更新项目失败: {str(e)}")


# ============================================================================
# DELETE /projects/{id} - 删除项目
# ============================================================================

@router.delete("/{project_id}", response_model=project.ProjectDeleteResponse)
async def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.ProjectDeleteResponse:
    """删除项目及其相关学习数据."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        # 使用 service 层进行级联删除
        result = study_service.delete_project_fastapi(db, project_id)

        return {
            "success": True,
            "deleted_count": result["deleted"],
            "total_deleted": result["total"],
            "message": f"已删除项目 #{project_id}，清理 {result['total']} 条相关数据",
        }
    except Exception as e:
        logger.exception(f"删除项目失败: {e}")
        return {"success": False, "error": str(e), "message": "删除失败"}


# ============================================================================
# GET /projects/{id}/roadmap - 加载路线图
# ============================================================================

@router.get("/{project_id}/roadmap", response_model=project.RoadmapResponse)
async def load_roadmap(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.RoadmapResponse:
    """加载指定项目的完整路线图."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        roadmap = study_service.load_roadmap_wrapper(db, project_id)
        return {"project_id": project_id, "roadmap": roadmap}
    except Exception as e:
        logger.exception(f"加载路线图失败: {e}")
        raise HTTPException(status_code=500, detail=f"路线图加载失败: {str(e)}")


# ============================================================================
# POST /projects/{id}/roadmap - 更新路线图
# ============================================================================

@router.post("/{project_id}/roadmap", response_model=project.RoadmapResponse)
async def update_roadmap(
    project_id: int,
    request: Dict[str, Any],
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.RoadmapResponse:
    """更新/替换项目的路线图."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        roadmap = request.get("roadmap", {})
        replace_result = study_service.replace_project_roadmap_fastapi(db, project_id, roadmap)

        return {"project_id": project_id, "roadmap": roadmap, "updated_at": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.exception(f"更新路线图失败: {e}")
        raise HTTPException(status_code=500, detail=f"路线图更新失败: {str(e)}")


# ============================================================================
# POST /projects/{id}/audit - 审计并重生成路线
# ============================================================================

@router.post("/{project_id}/audit", response_model=project.AuditResultResponse)
async def audit_and_rebuild(
    project_id: int,
    request: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.AuditResultResponse:
    """审计现有路线并自动补全遗漏，然后重生成所有内容."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        instruction = request.get("instruction", "")

        # 加载当前路线
        roadmap = study_service.load_roadmap_wrapper(db, project_id)

        # 审计并重写（如果必要）
        audited = study_service.audit_and_rewrite_roadmap_wrapper(
            roadmap, proj.topic, proj.background, proj.goal, proj.weekly_hours
        )

        # 替换路线
        replace_result = study_service.replace_project_roadmap_fastapi(db, project_id, audited)

        # 批量重生成内容
        regen_result = study_service.regenerate_all_content_fastapi(db, project_id, force=True)

        return {
            "project_id": project_id,
            "audited": True,
            "new_roadmap": audited,
            "regenerated_queued": regen_result.get("queued", 0),
            "regenerated_skipped": regen_result.get("skipped", 0),
            "message": f"路线已审计并重生成，排队 {regen_result.get('queued', 0)} 节内容",
        }
    except Exception as e:
        logger.exception(f"路线审计重建失败: {e}")
        raise HTTPException(status_code=500, detail=f"审计重建失败: {str(e)}")


# ============================================================================
# POST /projects/{id}/export - 导出学习路线
# ============================================================================

@router.post("/{project_id}/export", response_model=project.ExportResponse)
async def export_roadmap(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.ExportResponse:
    """导出项目的学习路线为 JSON bundle."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or proj.user_id != user_id:
            raise HTTPException(status_code=404, detail="项目不存在或无权限")

        json_content = study_service.export_roadmap_fastapi(db, project_id)
        return {
            "success": True,
            "project_id": project_id,
            "filename": f"learning_route_{proj.id}.json",
            "content": json_content,
        }
    except Exception as e:
        logger.exception(f"导出路线失败: {e}")
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


# ============================================================================
# POST /projects/{id}/import - 导入学习路线 (stub)
# ============================================================================

@router.post("/{project_id}/import", response_model=project.ImportResponse)
async def import_roadmap(
    project_id: int,
    file_data: dict = Body(...),  # In practice, use UploadFile
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> project.ImportResponse:
    """导入学习路线到已有项目."""
    # TODO: 实现导入逻辑
    return {"success": True, "message": "导入功能开发中"}
