import re
from urllib.parse import parse_qsl, urlencode
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from kanban.bootstrap.config import Settings
from kanban.modules.integrations.oauth.application import (
    CLIENT,
    CODEX,
    LIFETIME,
    SCOPE,
    Authorize,
    Exchange,
    GrantTarget,
)

router = APIRouter(route_class=DishkaRoute, include_in_schema=False)
CACHE = {"Cache-Control": "no-store", "Pragma": "no-cache"}


def fail(error: str) -> JSONResponse:
    return JSONResponse({"error": error}, status_code=400, headers=CACHE)


@router.get("/.well-known/oauth-protected-resource")
@router.get("/.well-known/oauth-protected-resource/mcp")
async def protected(settings: FromDishka[Settings]) -> dict[str, object]:
    return {
        "resource": settings.issuer + "/mcp",
        "authorization_servers": [settings.issuer],
        "scopes_supported": [SCOPE],
        "bearer_methods_supported": ["header"],
    }


@router.get("/.well-known/oauth-authorization-server")
async def metadata(settings: FromDishka[Settings]) -> dict[str, object]:
    return {
        "issuer": settings.issuer,
        "authorization_endpoint": settings.issuer + "/oauth/authorize",
        "token_endpoint": settings.issuer + "/api/v1/oauth/token",
        "authorization_response_iss_parameter_supported": True,
        "client_id_metadata_document_supported": True,
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_methods_supported": ["none"],
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": [SCOPE],
    }


class Decision(BaseModel):
    query: str = Field(max_length=8192)
    user_id: UUID
    allow: bool


def params(raw: str) -> dict[str, str]:
    try:
        pairs = parse_qsl(raw, keep_blank_values=True, max_num_fields=32, errors="strict")
    except ValueError:
        return {}
    values = dict(pairs)
    return values if len(values) == len(pairs) else {}


@router.post("/api/v1/oauth/consent")
async def consent(
    data: Decision, request: Request, action: FromDishka[Authorize], settings: FromDishka[Settings]
) -> JSONResponse:
    if (
        request.headers.get("authorization")
        or data.user_id != action.user.id
        or request.headers.get("origin", settings.issuer) != settings.issuer
    ):
        return fail("access_denied")
    q = params(data.query)
    resource = settings.issuer + "/mcp"
    target = GrantTarget(q.get("client_id", ""), resource)
    redirect = q.get("redirect_uri", "")
    if not target.accepts(redirect):
        return fail("invalid_client")
    reply = {"iss": settings.issuer}
    if "state" in q:
        reply["state"] = q["state"]
    challenge = q.get("code_challenge", "")
    if q.get("resource") != resource:
        reply["error"] = "invalid_target"
    elif q.get("scope", SCOPE).strip() != SCOPE:
        reply["error"] = "invalid_scope"
    elif (
        q.get("response_type") != "code"
        or q.get("code_challenge_method") != "S256"
        or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", challenge)
    ):
        reply["error"] = "invalid_request"
    elif not data.allow:
        reply["error"] = "access_denied"
    else:
        reply["code"] = await action.execute(challenge, target, redirect)
    return JSONResponse({"redirect": redirect + "?" + urlencode(reply)}, headers=CACHE)


@router.post("/api/v1/oauth/token")
async def token(
    request: Request, settings: FromDishka[Settings], action: FromDishka[Exchange]
) -> JSONResponse:
    if (
        request.headers.get("content-type", "").split(";")[0].strip().lower()
        != "application/x-www-form-urlencoded"
    ):
        return fail("invalid_request")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 8192:
            return fail("invalid_request")
        body.extend(chunk)
    try:
        q = params(body.decode("ascii"))
    except UnicodeError:
        return fail("invalid_request")
    if (
        q.get("client_id") not in (CLIENT, CODEX)
        or "authorization" in request.headers
        or "client_secret" in q
        or "client_assertion" in q
    ):
        return fail("invalid_client")
    resource = settings.issuer + "/mcp"
    target = GrantTarget(q["client_id"], resource)
    if q.get("resource", resource) != resource:
        return fail("invalid_target")
    if q.get("scope", SCOPE).strip() != SCOPE:
        return fail("invalid_scope")
    if q.get("grant_type") == "authorization_code":
        verifier = q.get("code_verifier", "")
        if (
            not target.accepts(q.get("redirect_uri", ""))
            or not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", verifier)
            or not q.get("code")
        ):
            return fail("invalid_grant")
        pair = await action.execute(target, q["code"], verifier, q["redirect_uri"])
    elif q.get("grant_type") == "refresh_token" and q.get("refresh_token"):
        pair = await action.execute(target, q["refresh_token"])
    else:
        return fail("unsupported_grant_type")
    if not pair:
        return fail("invalid_grant")
    return JSONResponse(
        {
            "token_type": "Bearer",
            "access_token": pair.access,
            "refresh_token": pair.refresh,
            "expires_in": LIFETIME,
            "scope": SCOPE,
        },
        headers=CACHE,
    )
