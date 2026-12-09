# Python remote shell on Windows 98

A small SSH server for Windows 98, written in Python 2.5. It is not the Cygwin
`sshd` (that needs NT-family services and does not run on 98). Instead it uses
paramiko 1.7.4 (pure Python SSH server library) and pycrypto 2.0.1 (crypto).
A normal `ssh` client can log in.

Layout:

- `win98/server/win98_sshd.py` - the server (Python 2.5 compatible)
- `win98/server/make_host_key.py` - creates the host key on the 98 box
- `win98/bundle.sh` - Linux side: fetch paramiko, serve files over HTTP

## 1. Linux side: serve the files

Network: LAN `192.168.1.0/24`, Linux box `192.168.1.106`.

    ./win98/bundle.sh fetch   # downloads paramiko-1.7.4.tar.gz, checks sha256
    ./win98/bundle.sh serve   # http://192.168.1.106:8000/ (uses ~/venv)

Leave `serve` running while you download on the 98 box.

## 2. Win98 side: install Cygwin Python

1. Run `setup-legacy.exe -X`.
2. On the connection page choose **Proxy settings from IE5** (not "Direct
   Connection", or it gets stuck).
3. In the package list select **python** and **python-crypto**. The
   `openssh` package is optional and does not provide a Windows 98 server, so
   you can skip it.
4. Finish the install (default `C:\cygwin`).

## 3. Win98 side: download the files

With Internet Explorer 5, open `http://192.168.1.106:8000/` and use
**Save Target As** for each file into `C:\win98agent\`:

- `win98_sshd.py`
- `make_host_key.py`
- `paramiko-1.7.4.tar.gz`

## 4. Win98 side: install paramiko and make a host key

Open the Cygwin bash shell and run:

    cd /cygdrive/c/win98agent
    tar xzf paramiko-1.7.4.tar.gz
    cd paramiko-1.7.4
    python setup.py install
    cd ..
    python make_host_key.py host_key
    echo yourpassword > win98sshd.passwd   (run in Cygwin bash, not COMMAND.COM)

Pick a real password for `win98sshd.passwd`. The file is plain text, so keep
it on the home network only.

## 5. Win98 side: start the server

    cd /cygdrive/c/win98agent
    python win98_sshd.py --port 2222 --password-file win98sshd.passwd --host-key host_key

It listens on all addresses on port 2222 and logs to the console.

## 6. Connect from Linux

Find the 98 machine's IP (`winipcfg` on Windows 98), then:

    ssh -p 2222 win98@<98-machine-ip>

Old Windows 98 SSH stacks use algorithms that modern OpenSSH disables by
default. If `ssh` refuses to connect, add the legacy algorithms:

    ssh -p 2222 \
      -o KexAlgorithms=+diffie-hellman-group1-sha1 \
      -o HostKeyAlgorithms=+ssh-rsa \
      -o Ciphers=+aes128-cbc,3des-cbc \
      -o MACs=+hmac-sha1 \
      win98@<98-machine-ip>

## 7. Stage 2: Python 2.7.9 without Cygwin

Same server, same files, on the Windows Python 2.7.9 build instead of Cygwin
Python 2.5. The Cygwin route above keeps working.

Inputs (on the 98 box, under `C:\Program Files\Python27`):

- Python 2.7.9 for Windows 98. The working copy is the unofficial archive.org
  zip listed in the README. Its readme says it needs KernelEx. The MSI from
  python.org would not install on the test machine.
- PyCrypto 2.6.1 for Python 2.7, win-32, from the anaconda channel package
  `pycrypto-2.6.1-py27h0c8e037_9.tar.bz2` (sha256
  `d697b927e211e3a1b51bf91a35cb1d3d143feedd54ad7d89e78746166771766f`). Its
  extension modules import only `python27.dll`, `MSVCR90.dll` and `KERNEL32`.
  Copy `Crypto\` and `pycrypto-2.6.1-py2.7.egg-info\` into
  `Lib\site-packages`.
- paramiko 1.7.4, pure Python, from the pinned sdist (sha256
  `7fb2de6f…27b641c`). Copy its `paramiko\` package into `Lib\site-packages`.

Run the server from the same folder as before:

    "C:\Program Files\Python27\python.exe" win98_sshd.py --port 2222 ^
        --password-file win98sshd.passwd --host-key host_key

`--shell` defaults to Cygwin bash (`C:\cygwin\bin\bash.exe`) on Windows when it
exists, otherwise `COMSPEC`. Bash gets `-i` for the interactive shell and
`-c` for one-line commands. Keys are read from `authorized_keys` beside the
server script, so key login works without HOME. `exit` ends the session.

Why `win98_compat.py` has a `ctypes` shim on Windows: PyCrypto 2.6.1 has no
`Crypto.Util.winrandom`, and its `OSRNG` opens the default key container.
Windows 98 fails that with `NTE_BAD_KEYSET` (0x80090009), so paramiko cannot
import. The shim swaps in `CryptAcquireContext` with `CRYPT_VERIFYCONTEXT`,
which needs no container. The shim only runs when `sys.platform` is `win32`;
Cygwin reports `cygwin`, so the Cygwin path is unchanged.

Measured on the 98 box, 2026-12-10, Windows 98 SE with KernelEx:

- `import paramiko` under Python 2.7.9: ok (paramiko 1.7.4, Desmond).
- paramiko's RNG pool returns 16 bytes that differ between two reads.
- Host login with password on port 2223, then `exec ver`: prints
  `Windows 98 [Version 4.10.2222]`.
- Interactive shell: the banner and prompt appear, and typed input is
  echoed. The output of `ver` did not come back in that session, and `exit`
  did not end it. Not fixed.
- The same `win98_sshd.py` and `win98_compat.py` run under Cygwin Python 2.5 on
  port 2224. Login and `exec uname -a` worked, through `/bin/bash`.

Desktop launcher (installed 2026-12-10): `C:\WINDOWS\Desktop\Win98 SSH Server
(Python).bat` starts the Python 2.7.9 server on port 2223 from
`C:\win98agent\py27srv` and keeps its window open. It was checked by starting
the same command: port 2223 answered. See AGENTS.md.

Not measured: the interactive shell on Python 2.7.9, longer sessions, and the
server started from a boot script.

## Options

    --host 0.0.0.0             listen address
    --port 2222                TCP port
    --user win98               user name
    --password-file FILE       first line is the password
    --host-key FILE            RSA host key (PEM)
    --shell SHELL              shell for interactive sessions (default:
                               /bin/bash on Cygwin, COMSPEC on Windows)

## Status

- Cygwin Python 2.5: `exec` verified on the 98 box (port 2224 test, 2026-12-10).
  The file the 2222 server runs is an older copy until it is restarted with
  the current files.
- Windows Python 2.7.9 (section 7): `exec` verified on port 2223, 2026-12-10.
  The interactive shell is not working yet.
- Linux with modern paramiko on Python 3: exec, exit codes, stderr,
  wrong-password rejection and the interactive shell (older test).
