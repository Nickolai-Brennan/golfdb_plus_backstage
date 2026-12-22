# Security boundaries

GitHub OAuth is required. The configured immutable provider ID resolves only the registered owner in the catalog. Permissioned user actions additionally require the owner entity reference. Catalog registration and deletion are disabled at runtime: review changes in Git. Scaffolder, cluster management and MCP action endpoints are not enabled in this portal.

| Connection | Private runtime variables | Allowed operations |
| --- | --- | --- |
| GitHub OAuth | AUTH_GITHUB_CLIENT_ID, AUTH_GITHUB_CLIENT_SECRET | Owner sign-in |
| GitHub catalog | GITHUB_TOKEN | Reviewed repository reads |
| Backstage metadata PostgreSQL | POSTGRES_HOST, POSTGRES_USER, POSTGRES_PASSWORD | Backstage managed metadata only |
| Developer API proxy | DATA_OPS_API_TOKEN | GET-only protected metadata |
| Developer API database | DATA_OPS_DATABASE_URL | Scoped read-only metadata transactions |
| Developer API draft register | DATA_OPS_REGISTER_JSON | Read disabled proposals |

Do not print secret values or add them to Git, browser bundles or CI artifacts. Test unauthenticated and non-owner denial before adding identities. The proxy relies on Backstage authentication, not just UI visibility; keep the sole-owner sign-in boundary in force. Retain verified TLS and keep operational metadata out of public artifacts.
