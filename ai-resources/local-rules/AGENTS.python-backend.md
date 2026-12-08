# Python Backend Rules

- Follow the project's declared Python version and dependency manager. Do not upgrade runtimes or dependencies without need.
- Keep handlers small, typed where useful, and explicit about validation and failure behavior.
- For services and scheduled work, add structured logs, health checks, graceful errors, timeouts, and bounded retries without logging secrets or personal data.
- Validate inputs at boundaries. Apply rate limits and quotas to public endpoints and paid-service calls.
- Keep credentials in environment variables or the platform secrets store; never commit secret values.
- Run focused tests and lint/type checks for changed behavior. Do not claim a check passed unless it ran.
