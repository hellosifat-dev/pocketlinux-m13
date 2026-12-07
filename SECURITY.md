# Security Policy — PocketLinux M13

## Scope

This security policy covers the PocketLinux M13 project scripts, documentation, and build tools.

## Reporting Vulnerabilities

If you discover a security issue in PocketLinux M13 scripts or documentation, please open a GitHub Issue marked **[SECURITY]** or contact via GitHub private message.

Do not publicly disclose security issues in Issues until they have been reviewed.

## Privacy Commitments

This project will never:
- Publish raw device partition backups
- Include IMEI, serial numbers, or device identity data
- Distribute private SSH keys or authentication credentials
- Include modem firmware or restricted binary files

## Device Security Notes

- Unlocked bootloader + Magisk = device is rooted
- Knox warranty bit is permanently tripped
- SSH must use key-based authentication only (no passwords)
- Authorized keys file must be managed by the device owner
- Do not expose SSH to untrusted networks
