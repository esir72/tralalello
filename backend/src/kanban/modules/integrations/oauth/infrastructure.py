from base64 import urlsafe_b64encode
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.infrastructure import digest
from kanban.modules.integrations.oauth.application import (
    CLIENT,
    CODEX,
    LIFETIME,
    GrantTarget,
    Tokens,
)


def issue() -> Tokens:
    return Tokens("sl_oauth_" + token_urlsafe(32), token_urlsafe(48))


class SqlGrants:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def authorize(self, uid: UUID, challenge: str, target: GrantTarget, redirect: str) -> str:
        code = token_urlsafe(32)
        await self.db.execute(text("DELETE FROM oauth_codes WHERE expires <= now()"))
        await self.db.execute(
            text("""INSERT INTO oauth_codes
 (digest,user_id,challenge,resource,client_id,redirect_uri)
 VALUES (:key,:uid,:challenge,:resource,:client,:redirect)"""),
            dict(
                key=digest(code),
                uid=uid,
                challenge=challenge,
                resource=target.resource,
                client=target.client_id,
                redirect=redirect,
            ),
        )
        return code

    async def redeem(
        self, code: str, verifier: str, target: GrantTarget, redirect: str
    ) -> Tokens | None:
        challenge = (
            urlsafe_b64encode(sha256(verifier.encode("ascii")).digest()).decode().rstrip("=")
        )
        uid = await self.db.scalar(
            text("""DELETE FROM oauth_codes
 WHERE digest=:key AND resource=:resource AND challenge=:challenge AND expires>now()
 AND client_id=:client AND redirect_uri=:redirect
 RETURNING user_id"""),
            dict(
                key=digest(code),
                resource=target.resource,
                challenge=challenge,
                client=target.client_id,
                redirect=redirect,
            ),
        )
        if not uid:
            return None
        pair = issue()
        await self.db.execute(
            text("""INSERT INTO api_tokens
 (user_id,name,digest,resource,expires,refresh_digest,client_id)
 VALUES (:uid,:name,:access,:resource,now()+make_interval(secs=>:ttl),:refresh,:client)"""),
            dict(
                uid=uid,
                resource=target.resource,
                client=target.client_id,
                name="Codex · MCP" if target.client_id == CODEX else "ChatGPT · MCP",
                access=digest(pair.access),
                refresh=digest(pair.refresh),
                ttl=LIFETIME,
            ),
        )
        return pair

    async def rotate(self, refresh: str, target: GrantTarget) -> Tokens | None:
        pair = issue()
        key = digest(refresh)
        gid = await self.db.scalar(
            text("""UPDATE api_tokens
 SET digest=:access,refresh_digest=:refresh,expires=now()+make_interval(secs=>:ttl)
 WHERE refresh_digest=:key AND resource=:resource AND created > now()-interval '30 days'
 AND coalesce(client_id,:legacy)=:client
 RETURNING id"""),
            dict(
                key=key,
                resource=target.resource,
                client=target.client_id,
                legacy=CLIENT,
                access=digest(pair.access),
                refresh=digest(pair.refresh),
                ttl=LIFETIME,
            ),
        )
        if not gid:
            # Reuse of an already exchanged refresh token revokes this grant only.
            await self.db.execute(
                text("""DELETE FROM api_tokens WHERE resource=:resource
 AND coalesce(client_id,:legacy)=:client
 AND id=(SELECT grant_id FROM used_refresh_tokens WHERE digest=:key)"""),
                dict(key=key, resource=target.resource, client=target.client_id, legacy=CLIENT),
            )
            return None
        await self.db.execute(
            text("""INSERT INTO used_refresh_tokens(digest,grant_id)
 VALUES (:key,:gid)"""),
            dict(key=key, gid=gid),
        )
        return pair
