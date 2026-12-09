# Win98Agent

Notes and tools for running a remote shell on Windows 98:

1. Installing **legacy-cygwin** on Windows 98 (`setup-legacy.exe`).
2. A remote shell for Windows 98, written in **Python 2.5.2** (Cygwin),
   that a normal `ssh` client can log in to.

Cygwin's `sshd.exe` does not run on Windows 98 (it needs NT-family services),
so remote access uses the Python server instead.

## Status

Tested on a real Windows 98 SE machine, 2026-12-10:

- Cygwin Python 2.5.2 + paramiko 1.7.4 (port 2222 in the docs):
  public-key login with no password prompt, one-line commands, interactive
  shell that ends on `exit`.
- Windows Python 2.7.9 + paramiko 1.7.4 + PyCrypto 2.6.1 (port 2223 with the
  desktop launcher): the same three checks. The shell is Cygwin bash, from
  `C:\cygwin\bin\bash.exe`.
- Password login also works on both.

Known limits:

- Only RSA keys work for login. paramiko 1.7.4 cannot read Ed25519 keys.
- The client needs legacy algorithm options (`diffie-hellman-group1-sha1`,
  `ssh-rsa`, `aes128-cbc`, `hmac-sha1`). Modern OpenSSH disables them by
  default.
- No pty. Full-screen programs do not work, and an interactive session
  interleaves its echo with the output (cosmetic).
- BusyBox 1.33 Win32 is not usable: it needs NT-only APIs such as
  `FindFirstVolumeW`. The 1.16.1 downloads are Linux-only.

## Test machine

The Compaq Evo N1020v used for these tests:

- English Windows 98 SE.
- Updates from https://archive.org/details/w98se-upd-r1, and KernelEx.
- Python 2.7.9 for Windows (non-Cygwin), downloaded from
  https://www.python.org/downloads/release/python-279/ as
  `python-2.7.9.msi`. MD5 `3ed20d8b06dcd339f814b38861f88fc9`, SHA-256
  `22f8a2b3231f9f671d660f149f7e60215b1908fa09fbb832123bf12a3e20b447`.
  Python 2.7.9 seems to need KernelEx on Win9x, per
  https://archive.org/details/python279win9x. The MSI would not install.

- Python 2.7.9 that runs on this machine: the unofficial archive.org build
  `Python 2.7.9 (Windows 98).zip` from https://archive.org/details/python279win9x
  (26536851 bytes, SHA-256 `a720b39e8d65b5e822f4154c28ffa6fd80a3a9ed9e4b030e8288c19607540803`,
  MD5 `5e665269bb19623d1379553b08ec3914`). Its readme says: usable on Windows 98
  through KernelEx; move `Python27` to `C:\Program Files`. Installed that way at
  `C:\Program Files\Python27`; `python.exe -V` prints `Python 2.7.9`.
  The zip also holds `Python27 registry.reg`, which was not imported.

The MSI is not committed: it is Python's own binary. Copy it from the
download page and check its hash.

## Desktop launcher

On the 98 box, a `.bat` on the desktop starts the Python 2.7.9 server:
`C:\WINDOWS\Desktop\Win98 SSH Server (Python).bat`. It serves port 2223
from `C:\win98agent\py27srv`. The Cygwin server keeps port 2222. The
launcher keeps its window open when the server stops. See AGENTS.md for
the rules an agent follows when it installs or changes the launcher.

## Layout

- `setup-legacy.exe` - Cygwin installer for Windows 98 (run with `-X`)
- `AGENTS.md` - rules for an agent working on the 98 box
- `docs/python-remote-shell.md` - setup guide for the remote shell
- `win98/readme.txt` - plain-text setup steps, served to the 98 box
- `win98/bundle.sh` - Linux side: fetch paramiko and serve files over HTTP
- `win98/server/win98_sshd.py` - the SSH server (Python 2.5 and 2.7)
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
