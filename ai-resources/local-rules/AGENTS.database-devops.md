# Database and DevOps Rules

- Treat production and shared systems as read-only unless the user explicitly authorizes a specific write or deployment.
- Never commit credentials, connection strings, private keys, or environment-specific secrets.
- Review migrations for data loss, lock duration, backward compatibility, and rollback limits before running them.
- Use least-privilege database accounts and scoped tokens. Prefer read-only modes for AI tools.
- Bound network calls with timeouts; use health checks and graceful failure handling for services and scheduled jobs.
- Do not deploy, destroy infrastructure, rotate credentials, or run destructive commands without explicit authorization.
