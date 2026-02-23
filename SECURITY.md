# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do NOT** open a public GitHub issue
2. Email the maintainer directly or use [GitHub's private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
3. Include a description of the vulnerability, steps to reproduce, and potential impact

We will acknowledge receipt within 48 hours and provide a fix timeline.

## Security Considerations

### Token Handling

- **Never commit** GitHub Personal Access Tokens (`ghp_...`) to version control
- Use environment variables or `.env` files (already in `.gitignore`)
- Rotate tokens immediately if accidentally exposed

### Principle of Least Privilege

When creating your token, grant only the scopes needed for your use case. See the [README](README.md) for the full scope list.

### Write Operations

This server includes tools that modify GitHub resources (create repos, merge PRs, delete branches, etc.). Review tool permissions carefully before granting access to AI agents.

## Supported Versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | Yes       |
