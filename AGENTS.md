# Agent instructions for Win98Agent

This repo sets up a remote shell on a Windows 98 machine (the Compaq Evo
N1020v test box). Read README.md first. Those notes are not repeated here.

## Desktop launcher (required)

When you set up or change the Python SSH server on the 98 box, install a
desktop launcher so the user can start the server by double-clicking:

- Path: `C:\WINDOWS\Desktop\Win98 SSH Server (Python).bat`
- It runs `win98_sshd.py` from `C:\win98agent\py27srv` with the Windows
  Python 2.7.9 at `C:\Program Files\Python27\python.exe`, port **2223**,
  and the password file and host key from that folder.
- Use a `.bat` file, not a `.lnk`. A `.bat` can be written from Cygwin
  with CRLF line endings. Check its SHA-256 after writing.
- The batch file keeps its window open and waits for a key press when the
  server stops, so the error is visible.
- Win98 runs COMMAND.COM, not cmd.exe. It has no `title` command and no
  `cd /d` switch. Write `cd \win98agent\py27srv`. An earlier launcher with
  `title` and `cd /d` printed both errors into a desktop `fault-1.txt` and
  ran Python from the wrong folder.
- Test the launcher on the 98 box itself, by double-clicking it or by
  reading the output the user sends. Starting COMMAND.COM through the SSH
  session hangs, so it does not prove anything about the `.bat`.

Port 2222 is the original Cygwin server, which `~/bin/ssh63_win98` uses. Do
not stop it or move the Python server onto 2222 without asking the user.

## Rules for working on the 98 box

- The 98 box is valuable and fragile. Read-only checks come first. Do not
  reboot it or install drivers without the user.
- Upload large files as base64 in 1 MB or smaller pieces, one SSH call per
  piece, with a size check and a hash check on the target after each piece.
  Raw binary over the Cygwin or Python SSH path is not byte-exact, and the
  SSH agent has stopped mid-transfer several times.
- Record each verified hash in the README or the decision notes.
- Do not commit installers or other binaries. Keep them out of git.

## Server behaviour (current)

- Keys: `authorized_keys` beside `win98_sshd.py`. Win98 has no HOME, so the
  server never reads `~/.ssh`. Put the user's RSA public key there.
- Shell: on Windows the default is Cygwin bash (`C:\cygwin\bin\bash.exe`),
  with `COMMAND.COM` as fallback. Bash gets `-i` interactively and `-c` for
  one-line commands. The Cygwin bin directory is put first on `PATH`.
- `exit` ends the session. The server stops the child after input ends.
- Port 2222: Cygwin Python 2.5 server. Port 2223: Python 2.7.9 server from the
  desktop launcher. Test copies on other ports must be stopped afterwards.
- The Cygwin test folder is `py25srv`, the Python 2.7 folder is `py27srv`.

## Things that were tried and dropped

- BusyBox 1.33 Win32 (`BusyBox-1.33_Win32.zip`): imports NT-only APIs
  (`FindFirstVolumeW` and more), so it cannot run on Win98. Do not retry it
  without a Win9x-compatible build.
- BusyBox 1.16.1 downloads: Linux binaries only.
- Starting COMMAND.COM over SSH: hangs. Test launchers on the box.

## Repository

- Do not commit installers or third-party archives: `*.msi`, `*.zip`,
  `*.exe` other than `setup-legacy.exe`. They are listed in `.gitignore`.
- Commit only source and docs. The server copies on the box must match the
  committed `win98/server/` files; check with sha256sum.
