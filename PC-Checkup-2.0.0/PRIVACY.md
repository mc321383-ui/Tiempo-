# Privacy

PC Checkup collects only the metrics needed to display its local monitor: CPU utilization, memory use, mounted-volume use, and battery status when available.

- Metrics are processed on the local computer.
- The application does not transmit metrics, usernames, IP addresses, process lists, serial numbers, or file contents to a server.
- Diagnostic logs are written under `%LOCALAPPDATA%\\PC Checkup\\logs` and contain application errors and lifecycle messages, not a full system inventory.
- Reports are exported only when the user explicitly chooses a destination.
- The installer installs per-user under `%LOCALAPPDATA%\\Programs`; it does not need administrator privileges.

The first build is distributed outside Microsoft Store. Windows security checks remain enabled. A newly built or unsigned application may be marked as unrecognized by SmartScreen even when it is not malicious. Verify the download source and its SHA-256 checksum before running it.
