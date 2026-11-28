# Reference Architecture

```mermaid
flowchart LR
 UI[UI or CLI] --> Domain[Domain Logic]
 Domain --> Ports[Explicit Host Interfaces]
 Ports --> Files[Owned Persistence]
 Ports --> Platform[Platform APIs]
 Ports --> Tools[Bounded Child Tools]
```

UI owns intent, domain logic owns reusable calculations, adapters own native resources and cleanup, persistence commits atomic snapshots, and tool adapters accept explicit paths/arguments/deadlines. Imports must not silently start services or change the host. Small cohesive scripts need not become many packages.
