# core — Minimal shared scientific contracts

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Units, identifiers, references and versioned capability protocols; no domain lifecycle or infrastructure.

Implemented: immutable dataset references, canonical JSON encoding with SHA-256 content digests and artifact verification, versioned capability descriptors, an allowlisted registry with exact version and schema matching, and versioned scientific tool descriptors.

Digests detect accidental corruption; they do not authenticate a producer. Unit contracts and event contracts remain design goals.
