# Win98Agent

Notes and instructions for:

1. Installing **legacy-cygwin** on Windows 98.
2. Enabling a remote-access option on Windows 98:
   - an **SSH server**, and/or
   - a **Python 2.5.2** based remote shell.

Status: early stage. Instructions will be added as they are verified on a real Win98 machine.

## Layout

- `setup-legacy.exe` - Cygwin installer for Windows 98 (run with `-X`)
- `docs/python-remote-shell.md` - setup guide for the remote shell
- `win98/server/win98_sshd.py` - SSH server for Python 2.5 (paramiko 1.7.4)
- `win98/server/make_host_key.py` - creates the host key on the 98 machine
- `win98/bundle.sh` - Linux side: fetch paramiko, serve files over HTTP

Cygwin's `sshd.exe` does not run on Windows 98 (it needs NT-family services),
so remote access uses the Python server instead.
