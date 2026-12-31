from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response

from app.api.v1.workspaces import Database, Identity, WriteIdentity
from app.schemas.cases import CaseAccess, CaseCreate, CasePage, CaseUpdate
from app.services import cases, erasure
from vaidya_contracts.models import ClinicalCase

router = APIRouter(prefix="/workspaces/{workspace_id}/cases", tags=["Cases"])
IfMatch = Annotated[str | None, Header(alias="If-Match")]


def _etag(response: Response, case: ClinicalCase) -> ClinicalCase:
    response.headers["ETag"] = f'"{case.version}"'
    return case


@router.get("", operation_id="listCases")
def list_cases(
    workspace_id: UUID,
    db: Database,
    identity: Identity,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    cursor: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
    include_archived: bool = False,
    q: Annotated[str | None, Query(max_length=200, pattern=r"^[^\x00-\x1f\x7f]*$")] = None,
    status: Literal["OPEN", "CLOSED", "ARCHIVED"] | None = None,
) -> CasePage:
    return cases.list_cases(
        db,
        identity,
        workspace_id,
        limit,
        cursor,
        include_archived=include_archived,
        search=q,
        status=status,
    )


@router.post("", operation_id="createCase", status_code=201)
def create_case(
    workspace_id: UUID,
    body: CaseCreate,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> ClinicalCase:
    return _etag(
        response, cases.create_case(db, identity.user_id, workspace_id, idempotency_key, body)
    )


@router.get("/{case_id}", operation_id="getCase")
def get_case(
    workspace_id: UUID, case_id: UUID, response: Response, db: Database, identity: Identity
) -> ClinicalCase:
    return _etag(response, cases.get_case(db, identity.user_id, workspace_id, case_id))


@router.delete("/{case_id}", status_code=202, operation_id="eraseCase")
def erase_case(
    workspace_id: UUID, case_id: UUID, db: Database, identity: WriteIdentity
) -> Response:
    erasure.request_case_erasure(db, identity.user_id, workspace_id, case_id)
    return Response(status_code=202, headers={"X-Retention-Notice": erasure.BACKUP_NOTICE})


@router.put("/{case_id}/legal-hold", status_code=204, operation_id="setCaseLegalHold")
def set_legal_hold(
    workspace_id: UUID, case_id: UUID, db: Database, identity: WriteIdentity
) -> Response:
    erasure.set_legal_hold(db, identity.user_id, workspace_id, case_id, active=True)
    return Response(status_code=204)


@router.get("/{case_id}/legal-hold", operation_id="getCaseLegalHold")
def get_legal_hold(workspace_id: UUID, case_id: UUID, db: Database, identity: Identity) -> bool:
    return erasure.read_legal_hold(db, identity.user_id, workspace_id, case_id)


@router.delete("/{case_id}/legal-hold", status_code=204, operation_id="releaseCaseLegalHold")
def release_legal_hold(
    workspace_id: UUID, case_id: UUID, db: Database, identity: WriteIdentity
) -> Response:
    erasure.set_legal_hold(db, identity.user_id, workspace_id, case_id, active=False)
    return Response(status_code=204)


@router.patch("/{case_id}", operation_id="updateCase")
def update_case(
    workspace_id: UUID,
    case_id: UUID,
    body: CaseUpdate,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    if_match: IfMatch = None,
) -> ClinicalCase:
    return _etag(
        response, cases.edit_case(db, identity.user_id, workspace_id, case_id, if_match, body)
    )


@router.post("/{case_id}/archive", operation_id="archiveCase")
def archive_case(
    workspace_id: UUID,
    case_id: UUID,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    if_match: IfMatch = None,
) -> ClinicalCase:
    return _etag(
        response, cases.edit_case(db, identity.user_id, workspace_id, case_id, if_match, "archive")
    )


@router.post("/{case_id}/restore", operation_id="restoreCase")
def restore_case(
    workspace_id: UUID,
    case_id: UUID,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    if_match: IfMatch = None,
) -> ClinicalCase:
    return _etag(
        response, cases.edit_case(db, identity.user_id, workspace_id, case_id, if_match, "restore")
    )


@router.get("/{case_id}/access", operation_id="getCaseAccess")
def get_case_access(
    workspace_id: UUID, case_id: UUID, response: Response, db: Database, identity: Identity
) -> CaseAccess:
    access, version = cases.read_case_access(db, identity.user_id, workspace_id, case_id)
    response.headers["ETag"] = f'"{version}"'
    return access


@router.put("/{case_id}/access", operation_id="replaceCaseAccess")
def replace_case_access(
    workspace_id: UUID,
    case_id: UUID,
    body: CaseAccess,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    if_match: IfMatch = None,
) -> CaseAccess:
    access, version = cases.change_case_access(
        db, identity.user_id, workspace_id, case_id, if_match, body
    )
    response.headers["ETag"] = f'"{version}"'
    return access
