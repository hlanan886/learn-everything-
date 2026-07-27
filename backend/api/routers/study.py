"""Study workbench API routes.

Handles loading of workbench state, node selection, status updates, etc.
This is TASK-06 - API Routes layer, only calls services without business logic.
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import Field
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.orm import Session

from backend.deps import get_db
from backend.services import study_service
from backend.schemas import project, node, workbench


router = APIRouter(
    prefix="/workbench",
    tags=["study_workbench"],
    responses={404: {"description": "Not found"}},
)


@router.get("/state/{project_id}", response_type=Dict[str, Any])
async def load_workbench_state(
    project_id: int,
    db: Session = Depends(get_db),
):
    """加载工作台面状态（项目+课程列表+进度）。

    Args:
        project_id: 项目ID

    Returns:
        包含项目信息、课程选项、进度、今日任务等工作台面完整状态

    Raises:
        HTTPException: 项目不存在时返回 404
    """
    try:
        result = study_service.load_workbench_state(db, project_id)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/state/{project_id}/{node_id}", response_model=node.WorkbenchResponse)
async def load_workbench_node(
    project_id: int,
    node_id: int,
    db: Session = Depends(get_db),
):
    """加载特定节点的详细内容（用于工作台选中节点后显示）。

    Args:
        project_id: 项目 ID
        node_id: 知识点 ID

    Returns:
        WorkbenchResponse 包含当前节点的详细内容

    Raises:
        HTTPException: 节点不存在时返回 404
    """
    try:
        result = study_service.load_workbench_state(db, project_id, node_id)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/status/{node_id}", response_model=workbench.NodeActionResponse)
async def update_node_status(
    node_id: int,
    request: workbench.NodeStatusUpdate,
    db: Session = Depends(get_db),
):
    """更新节点的学习状态（学习/掌握/跳过）。

    Args:
        node_id: 节点 ID
        request: 包含新状态和 user_id 的请求体

    Returns:
        NodeActionResponse 包含操作结果和消息
    """
    try:
        result = study_service._set_status(db, node_id, request.status, request.user_id)
        # result 是 (message, progress_md, course_choices) 元组
        return {
            "success": True,
            "message": result[0],
            "data": {"progress": result[1], "choices": result[2]}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"❌ {str(e)}",
            "data": None
        }


@router.post("/navigate/{direction}", response_model=workbench.NodeActionResponse)
async def navigate_node(
    direction: str,  # "prev" or "next"
    project_id: int,
    current_node_id: int,
    db: Session = Depends(get_db),
):
    """导航到上一个或下一个节点。

    Args:
        direction: "prev" 或 "next"
        project_id: 项目 ID
        current_node_id: 当前节点 ID

    Returns:
        NodeActionResponse 包含导航结果
    """
    try:
        result = study_service._navigate_node(db, project_id, current_node_id, direction)
        # result 是多个输出的元组
        return {
            "success": True,
            "message": "导航成功",
            "data": {"result": result}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"导航失败: {str(e)}",
            "data": None
        }


@router.post("/add", response_model=workbench.NodeActionResponse)
async def add_node(
    project_id: int,
    request: project.LearningProjectCreate = Body(...),
    stage: str = Field("base", description="学习阶段: base/strengthen/sprint"),
    code: Optional[str] = None,
    difficulty: int = Field(3, ge=1, le=5),
    hours: float = Field(2.0, gt=0),
    db: Session = Depends(get_db),
):
    """添加新课程节点到指定项目。

    Args:
        project_id: 目标项目 ID
        request: 项目名称、主题等信息
        stage: 学习阶段
        code: 节点编号（可选）
        difficulty: 难度 (1-5)
        hours: 预估学时

    Returns:
        NodeActionResponse 包含操作结果
    """
    try:
        result = study_service._add_node(
            db, project_id, request.title, request.description or "",
            stage, code or "", difficulty, hours
        )
        return {
            "success": True,
            "message": result[0],
            "data": {"choices": result[1], "progress": result[2]}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"添加失败: {str(e)}",
            "data": None
        }
