# ADR 0001: Explicit Offline Boundaries

Status: proposed template; consuming owner must accept or replace.
Context: tools, inert snapshots and restricted prerequisites have different readiness.
Decision: keep canonical domain guides; declare module inputs, side effects and targets; build in a new owned root with network denied. Retain immutable identities and provenance.
Tradeoffs: strict isolation exposes platform requirements and integration limits. Record failures before considering exceptions.
Validation: actual build/run, invalid input and cancellation with exact output paths and exit codes.
