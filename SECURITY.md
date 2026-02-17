# Security Policy

## Supported Versions

This project is currently maintained from the latest `main` branch.

## Reporting a Vulnerability

If you find a security issue, do not open a public issue with exploit details.

Please report with:

- affected version/commit
- steps to reproduce
- impact assessment
- suggested remediation (if available)

## Scope Notes

- Auth tokens must never be committed or persisted in project state/profile outputs.
- Logs should always redact token-like values.

