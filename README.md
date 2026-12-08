# Win98Agent

Notes and tools for running a remote shell on Windows 98:

1. Installing **legacy-cygwin** on Windows 98 (`setup-legacy.exe`).
2. A remote shell for Windows 98, written in **Python 2.5.2** (Cygwin),
   that a normal `ssh` client can log in to.

Cygwin's `sshd.exe` does not run on Windows 98 (it needs NT-family services),
so remote access uses the Python server instead.

## Status

Working on a real Windows 98 machine (Cygwin Python 2.5.2 + paramiko 1.7.4):

- password login
- public-key login from `~/.ssh/authorized_keys` (RSA keys only)
- `exec` commands with exit status and stderr
- interactive shell with CRLF output, typed-input handling and terminal size

Known limits:

- Only RSA keys work for login. paramiko 1.7.4 cannot read Ed25519 keys.
- The client needs legacy algorithm options (`diffie-hellman-group1-sha1`,
  `ssh-rsa`, `aes128-cbc`, `hmac-sha1`). Modern OpenSSH disables them by
  default.
- The shell has no real pty, so full-screen programs will not work.

## Layout

- `setup-legacy.exe` - Cygwin installer for Windows 98 (run with `-X`)
- `docs/python-remote-shell.md` - setup guide for the remote shell
- `win98/readme.txt` - plain-text setup steps, served to the 98 box
- `win98/bundle.sh` - Linux side: fetch paramiko and serve files over HTTP
- `win98/server/win98_sshd.py` - the SSH server (Python 2.5 compatible)
- `win98/server/make_host_key.py` - creates the host key on the 98 machine
- `win98/server/win98_compat.py` - works around an RNG read error on Win98;
  must be imported before paramiko

## Quick start

On Linux, fetch the bundle and serve it on the LAN:

    ./win98/bundle.sh fetch
    ./win98/bundle.sh serve

On the Win98 box, follow `win98/readme.txt` (or `docs/python-remote-shell.md`).
Downloads come from `http://<linux-ip>:8000/`.

Secrets are never committed: `*.passwd`, `host_key`, and `bundle/` are in
`.gitignore`.
