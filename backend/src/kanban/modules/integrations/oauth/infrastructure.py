from base64 import urlsafe_b64encode
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.infrastructure import digest
from kanban.modules.integrations.oauth.application import LIFETIME, Tokens


def issue() -> Tokens:
    return Tokens("sl_oauth_" + token_urlsafe(32), token_urlsafe(48))


class SqlGrants:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def authorize(self, uid: UUID, challenge: str, resource: str) -> str:
        code = token_urlsafe(32)
        await self.db.execute(text("DELETE FROM oauth_codes WHERE expires <= now()"))
        await self.db.execute(
            text("""INSERT INTO oauth_codes(digest,user_id,challenge,resource)
 VALUES (:key,:uid,:challenge,:resource)"""),
            dict(key=digest(code), uid=uid, challenge=challenge, resource=resource),
        )
        return code

    async def redeem(self, code: str, verifier: str, resource: str) -> Tokens | None:
        challenge = (
            urlsafe_b64encode(sha256(verifier.encode("ascii")).digest()).decode().rstrip("=")
        )
        uid = await self.db.scalar(
            text("""DELETE FROM oauth_codes
 WHERE digest=:key AND resource=:resource AND challenge=:challenge AND expires>now()
 RETURNING user_id"""),
            dict(key=digest(code), resource=resource, challenge=challenge),
        )
        if not uid:
            return None
        pair = issue()
        await self.db.execute(
            text("""INSERT INTO api_tokens
 (user_id,name,digest,resource,expires,refresh_digest)
 VALUES (:uid,'ChatGPT · MCP',:access,:resource,now()+make_interval(secs=>:ttl),:refresh)"""),
            dict(
                uid=uid,
                resource=resource,
                access=digest(pair.access),
                refresh=digest(pair.refresh),
                ttl=LIFETIME,
            ),
        )
        return pair

    async def rotate(self, refresh: str, resource: str) -> Tokens | None:
        pair = issue()
        key = digest(refresh)
        gid = await self.db.scalar(
            text("""UPDATE api_tokens
 SET digest=:access,refresh_digest=:refresh,expires=now()+make_interval(secs=>:ttl)
 WHERE refresh_digest=:key AND resource=:resource AND created > now()-interval '30 days'
 RETURNING id"""),
            dict(
                key=key,
                resource=resource,
                access=digest(pair.access),
                refresh=digest(pair.refresh),
                ttl=LIFETIME,
            ),
        )
        if not gid:
            # Reuse of an already exchanged refresh token revokes this grant only.
            await self.db.execute(
                text("""DELETE FROM api_tokens WHERE resource=:resource
 AND id=(SELECT grant_id FROM used_refresh_tokens WHERE digest=:key)"""),
                dict(key=key, resource=resource),
            )
            return None
        await self.db.execute(
            text("""INSERT INTO used_refresh_tokens(digest,grant_id)
 VALUES (:key,:gid)"""),
            dict(key=key, gid=gid),
        )
        return pair
