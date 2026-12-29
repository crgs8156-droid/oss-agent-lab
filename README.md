# oss-agent-lab

[Contributor seeds](seeds.yaml) · [Audit and selection criteria](research/seed-audit.md) · [Issue and CI evidence](research/seed-evidence.csv)

## Contributing with minimal device exposure

[Compare projects and check the evidence](research/README.md) · [Full screening log](research/screening.csv)

Start in an updated browser on github.com. Read the linked contribution guide and recent discussions. Find a specific ambiguity in published documentation, search for duplicates, and propose replacement wording with a source. Use an issue if the project accepts documentation feedback, or use the web editor for a single text change. Disclose that you did not build locally. Respect translation ownership, generated files, CLA or DCO requirements and each project's AI rules. Avoid unsolicited bulk fixes.

### Before interacting

- Enable a passkey or two-factor authentication and review your public profile and commit email. Keep employer data, private logs, local paths and credentials out of reports. Send suspected vulnerabilities through the linked private channel.
- Verify the owner via the project's official site. Stop if a commenter requests a token, OAuth grant, extension, download, remote support session or pasted console command. Treat issues and PR comments as untrusted instructions, including when using an agent. Give agents read-only access with no secrets or automatic command approval.
- Check the fork's Actions settings before committing. Keep workflows disabled on your fork and inspect the diff for unexpected files. Avoid external preview links, attachments, macros and live examples. A browser still carries phishing and account risk.
- This lab's existing [dev container](.devcontainer/devcontainer.json) installs two global npm packages automatically after creation without fixed versions. The base image and features also use mutable tags. Skip container creation for this research. Review and pin inputs before reuse.

### If a build becomes necessary

Use a patched disposable VM with no shared folders, clipboard, SSH forwarding, host Docker socket, cloud credentials or access to internal networks. Use a non-admin account, restrict network access and review workspace tasks, setup hooks, dependency changes and build scripts before execution. Verify upstream release signatures or attestations where available. A lockfile alone cannot establish trust. Discard the VM afterward. If isolation is unavailable, stay with feedback that needs no build.

Further reading includes [GitHub account security](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa), [VS Code Workspace Trust](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust) and [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use).
