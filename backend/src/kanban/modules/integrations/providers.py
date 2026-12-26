from dishka import Provider, Scope

from kanban.modules.integrations.application import (
    GetTokens,
    IntegrationsStore,
    IssueToken,
    RevokeToken,
)
from kanban.modules.integrations.infrastructure import SqlIntegrationsStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlIntegrationsStore, provides=IntegrationsStore)
    for cls in (
        IssueToken,
        GetTokens,
        RevokeToken,
    ):
        p.provide(cls)
    return p
