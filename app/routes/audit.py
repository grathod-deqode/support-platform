from fastapi import APIRouter, Depends

from app.dependencies import require_roles
from app.schemas import AuditLogResponse
from app.storage import list_audit_logs


router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=list[AuditLogResponse])
def get_audit_logs(
    current_user: dict = Depends(require_roles("admin")),
):
    return list_audit_logs()
