from dishka import Provider, Scope

from kanban.modules.integrations.application import (
    GetTokens,
    IntegrationsStore,
    IssueToken,
    RevokeToken,
)
from kanban.modules.integrations.infrastructure import SqlIntegrationsStore
from kanban.modules.integrations.oauth.application import Authorize, Exchange, Grants
from kanban.modules.integrations.oauth.infrastructure import SqlGrants


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlIntegrationsStore, provides=IntegrationsStore)
    p.provide(SqlGrants, provides=Grants)
    for cls in (
        Authorize,
        Exchange,
        IssueToken,
        GetTokens,
        RevokeToken,
    ):
        p.provide(cls)
    return p
