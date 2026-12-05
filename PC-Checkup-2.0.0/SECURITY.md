# Security policy

## Scope

PC Checkup is a local, read-only system monitor. It reads basic CPU, RAM, mounted-volume and battery metrics. It does not delete files, terminate processes, change system settings, install services, create scheduled tasks, or send telemetry.

## Reporting a vulnerability

Do not publish secrets, private logs, or personal data in a public issue. Open a private security advisory in the GitHub repository when that feature is enabled, or contact the repository maintainer using the verified contact published in the repository profile.

## Release verification

Windows release artifacts are built on GitHub-hosted Windows runners. The workflow creates SHA-256 checksums. Authenticode signing is optional and is enabled only when the maintainer configures a real code-signing certificate in repository Actions secrets. A self-signed certificate is not presented as proof of publisher identity.

Never disable Microsoft Defender, SmartScreen, or Smart App Control to run this software.
