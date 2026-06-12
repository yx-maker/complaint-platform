"""
导出路由 - PDF 导出功能
使用 base64 JSON 返回，避免 Starlette Latin-1 编码问题
"""
import os
import base64
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Post, User
from app.schemas import ResponseSchema
from app.auth import get_current_user
from app.dependencies import get_post_by_id
from app.services.pdf_service import generate_proposal_pdf

router = APIRouter(prefix="/export", tags=["导出"])


@router.post("/pdf/{post_id}")
async def export_pdf(
    post: Post = Depends(get_post_by_id),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    将诉求导出为正式建议书 PDF

    - 需要登录
    - 仅帖子作者可导出
    - 返回 PDF 文件的 base64 编码 + 文件名
    """
    # 权限检查：仅作者可导出
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅帖子作者可导出 PDF"
        )

    # 作者名称
    author_name = "匿名用户" if post.is_anonymous else (
        post.author.nickname if post.author else "未知用户"
    )

    # 生成标题
    title = f"诉求建议书 - {post.category}"

    # 生成 PDF
    try:
        pdf_path = generate_proposal_pdf(
            title=title,
            complaint_content=post.complaint_content,
            suggestion_content=post.suggestion_content,
            category=post.category,
            city=post.city,
            emotion_tag=post.emotion_tag,
            ai_suggestion=post.ai_suggestion,
            author_name=author_name,
            created_at=post.created_at,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PDF 生成失败: {str(e)}"
        )

    # 读取 PDF 并转为 base64
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    # 清理临时文件
    try:
        os.unlink(pdf_path)
    except OSError:
        pass

    pdf_base64 = base64.b64encode(pdf_bytes).decode("ascii")
    download_name = f"proposal_{post.created_at.strftime('%Y%m%d')}.pdf"

    # 直接构造 JSON 响应，绕过 Pydantic 序列化
    body = json.dumps({
        "code": 0,
        "message": "success",
        "data": {
            "pdf_base64": pdf_base64,
            "filename": download_name,
            "size": len(pdf_bytes),
        }
    }, ensure_ascii=False).encode("utf-8")

    return Response(
        content=body,
        media_type="application/json; charset=utf-8",
    )
