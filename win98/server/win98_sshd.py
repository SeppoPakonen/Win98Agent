#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Minimal SSH server for Windows 98 (Cygwin Python 2.5.2).
#
# Built on paramiko 1.7.4 (pure Python) + pycrypto 2.0.1 (Cygwin package
# python-crypto). Serves password-authenticated "exec" and "shell" sessions
# using plain pipes (no pty), so the client gets a non-interactive-ish shell.
#
# Python 2.5 rules: no "with" statement, no "except X as e", no str.format,
# no print() call. Keep it that way: this file must run on the 98 machine.
#
# Usage:
#   python win98_sshd.py --password-file win98sshd.passwd --host-key host_key
#
# Password file: first line is the password. Keep it out of git.

import os
import socket
import subprocess
import sys
import threading
import time
import optparse
import traceback


import win98_compat  # must come before paramiko (see that file)

import paramiko


def log(msg):
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


class Options(object):
    pass


def load_authorized_keys(path):
    """Return the set of (key type, base64 blob) pairs from authorized_keys.

    Lines may carry options before the key type, and may have CRLF endings
    if the file was edited on Windows. Comments and blank lines are skipped.
    """
    found = set()
    try:
        f = open(path, "r")
    except IOError:
        return found
    try:
        lines = f.readlines()
    finally:
        f.close()
    for line in lines:
        parts = line.strip().split()
        if not parts or parts[0].startswith("#"):
            continue
        for i in range(len(parts) - 1):
            if parts[i].startswith("ssh-"):
                found.add((parts[i], parts[i + 1]))
                break
    return found


def key_is_authorized(key, path):
    # paramiko 1.7.4 only handles RSA keys here, so this only matches ssh-rsa.
    entry = (key.get_name(), key.get_base64())
    return entry in load_authorized_keys(path)


class ShellServer(paramiko.ServerInterface):
    """Per-connection SSH server interface."""

    def __init__(self, opts):
        self.opts = opts
        # threading.Event has no is_set() in Python 2.5, so use a plain flag.
        self.event = threading.Event()
        self.requested = False
        self.term = None
        self.width = None
        self.height = None
        self.command = None  # set for "exec" requests, None for "shell"

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def get_allowed_auths(self, username):
        return "publickey,password"

    def check_auth_password(self, username, password):
        if username == self.opts.user and password == self.opts.password:
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def check_auth_publickey(self, username, key):
        if username != self.opts.user:
            return paramiko.AUTH_FAILED
        if key_is_authorized(key, self.opts.authorized_keys):
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def check_channel_pty_request(self, channel, term, width, height,
                                  pixelwidth, pixelheight, modes):
        # No real pty on Win98, but remember the size and terminal type so
        # the shell and programs such as ls can lay out output correctly.
        self.term = term
        self.width = width
        self.height = height
        return True

    def check_channel_shell_request(self, channel):
        self.requested = True
        self.event.set()
        return True

    def check_channel_exec_request(self, channel, command):
        self.command = command
        self.requested = True
        self.event.set()
        return True


# Byte constants that work on Python 2.5 (str) and Python 3 (bytes).
CR = "\r".encode("ascii")
LF = "\n".encode("ascii")
CRLF = "\r\n".encode("ascii")


def to_crlf(data):
    """Terminal line endings: LF -> CRLF (no real pty, so do it here)."""
    return data.replace(CRLF, LF).replace(LF, CRLF)


def pump_output(fd, chan, send, crlf=False):
    """Copy bytes from a child pipe (fd) to the channel until EOF."""
    try:
        while True:
            data = os.read(fd, 4096)
            if not data:
                break
            if crlf:
                data = to_crlf(data)
            send(data)
    except (OSError, IOError, socket.error):
        pass


def pump_input(chan, proc, echo=False):
    """Copy bytes from the SSH channel into the child's stdin.

    With echo=True the input is also echoed back. Enter arrives as CR, which
    bash wants as LF.
    """
    try:
        while True:
            data = chan.recv(4096)
            if not data:
                break
            data = data.replace(CRLF, LF).replace(CR, LF)
            if echo:
                chan.send(to_crlf(data))
            proc.stdin.write(data)
            proc.stdin.flush()
            if data.strip().lower() == "exit":
                # The shell was told to exit; stop reading input so the
                # session can end (see run_session).
                break
    except (OSError, IOError, socket.error):
        pass
    try:
        proc.stdin.close()
    except (OSError, IOError):
        pass


def stop_after_input(inp, proc):
    inp.join()
    time.sleep(2)
    if proc.poll() is None:
        try:
            proc.kill()
        except AttributeError:
            # Python 2.5 (Cygwin) has no Popen.kill.
            os.kill(proc.pid, 15)


def run_session(chan, srv, opts):
    if srv.command is not None:
        # exec: a one-line command. Bash-style shells get "-c"; any other
        # shell gets the command string through the system shell.
        if os.path.basename(opts.shell).lower().startswith("bash"):
            argv = [opts.shell, "-c", srv.command]
            use_shell = False
        else:
            argv = srv.command
            use_shell = True
    else:
        # bash needs -i for an interactive shell. COMMAND.COM does not
        # know that flag, so it is passed only to bash-style shells.
        argv = [opts.shell]
        if os.path.basename(opts.shell).lower().startswith("bash"):
            argv.append("-i")
        use_shell = False

    env = dict(os.environ)
    if sys.platform == "win32" and os.path.basename(opts.shell).lower().startswith("bash"):
        # Cygwin bash started from Windows inherits the Windows PATH, which has
        # no Cygwin tools (uname, ls). Put the Cygwin bin directory first.
        env["PATH"] = os.path.dirname(opts.shell) + ";" + env.get("PATH", "")
    if srv.width:
        env["COLUMNS"] = str(srv.width)
    if srv.height:
        env["LINES"] = str(srv.height)
    if srv.term:
        env["TERM"] = srv.term

    proc = subprocess.Popen(argv, shell=use_shell, env=env,
                            stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)

    threads = [
        threading.Thread(target=pump_output,
                         args=(proc.stdout.fileno(), chan, chan.send,
                               not use_shell)),
        threading.Thread(target=pump_output,
                         args=(proc.stderr.fileno(), chan, chan.send_stderr,
                               not use_shell)),
    ]
    for t in threads:
        t.setDaemon(True)
        t.start()

    # No server-side echo: the shell already echoes typed input (doubling it
    # made "ls" show up as "llss").
    inp = threading.Thread(target=pump_input, args=(chan, proc, False))
    inp.setDaemon(True)
    inp.start()

    if not use_shell:
        # Interactive: once input has ended (exit typed, or the client closed
        # the channel), give the shell a moment, then stop it. Without this a
        # COMMAND.COM or bash that ignores EOF keeps the session open.
        threading.Thread(target=stop_after_input,
                         args=(inp, proc)).start()

    status = proc.wait()
    # Let the output pumps drain before closing the channel.
    for t in threads:
        t.join(5)

    if status < 0:
        status = 1
    chan.send_exit_status(status)


def handle_client(client, addr, opts, host_key):
    log("connection from %s:%d" % addr)
    transport = None
    try:
        transport = paramiko.Transport(client)
        transport.add_server_key(host_key)
        srv = ShellServer(opts)
        transport.start_server(server=srv)

        chan = transport.accept(20)
        if chan is None:
            log("no channel opened by %s:%d" % addr)
            return

        srv.event.wait(10)
        if not srv.requested:
            log("no shell/exec request from %s:%d" % addr)
            return

        log("session for %s from %s:%d (%s)" %
            (opts.user, addr[0], addr[1],
             srv.command is not None and "exec" or "shell"))
        run_session(chan, srv, opts)
        chan.close()
    except (paramiko.SSHException, socket.error, OSError, IOError):
        err = sys.exc_info()[1]
        log("error with %s:%d: %s" % (addr[0], addr[1], str(err)))
    except Exception:
        # Anything else would otherwise end this thread silently and leave
        # the client waiting forever. Print the traceback so it can be seen.
        log("unexpected error with %s:%d:" % (addr[0], addr[1]))
        traceback.print_exc(file=sys.stderr)
    finally:
        if transport is not None:
            transport.close()
        try:
            client.close()
        except socket.error:
            pass


def default_shell():
    if sys.platform == "win32":
        # Cygwin bash from the standard install. It gives one-line commands
        # and a working exit. COMMAND.COM is the fallback if Cygwin is absent.
        bash = "C:\\cygwin\\bin\\bash.exe"
        if os.path.exists(bash):
            return bash
        return os.environ.get("COMSPEC", "COMMAND.COM")
    return "/bin/bash"


def parse_args():
    parser = optparse.OptionParser(usage="%prog [options]")
    parser.add_option("--host", default="0.0.0.0",
                      help="address to listen on (default: %default)")
    parser.add_option("--port", type="int", default=2222,
                      help="TCP port to listen on (default: %default)")
    parser.add_option("--user", default="win98",
                      help="login user name (default: %default)")
    parser.add_option("--password-file", default="win98sshd.passwd",
                      help="file whose first line is the password")
    parser.add_option("--host-key", default="host_key",
                      help="PEM RSA host key file (see make_host_key.sh)")
    # Windows (Python 2.7 without Cygwin): COMSPEC, normally COMMAND.COM.
    parser.add_option("--shell", default=default_shell(),
                      help="shell used for interactive sessions (default: %default)")
    # Default: authorized_keys beside this script. Win98 has no HOME, so the
    # old ~/.ssh default never matched and every login fell back to password.
    parser.add_option("--authorized-keys",
                      default=os.path.join(
                          os.path.dirname(os.path.abspath(sys.argv[0])),
                          "authorized_keys"),
                      help="public keys allowed to log in (default: %default)")
    opts, args = parser.parse_args()
    if args:
        parser.error("unexpected arguments: %s" % " ".join(args))
    return opts


def main():
    opts = parse_args()

    pf = open(opts.password_file, "r")
    try:
        # strip(), not rstrip("\r\n"): Windows COMMAND.COM "echo x > file"
        # writes a trailing space before the redirect, and that space is
        # not part of the password.
        opts.password = pf.readline().strip()
    finally:
        pf.close()
    if not opts.password:
        log("password file %s is empty" % opts.password_file)
        return 1

    host_key = paramiko.RSAKey(filename=opts.host_key)

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind((opts.host, opts.port))
    listener.listen(5)
    log("listening on %s:%d as user %s" % (opts.host, opts.port, opts.user))

    while True:
        client, addr = listener.accept()
        t = threading.Thread(target=handle_client,
                             args=(client, addr, opts, host_key))
        t.setDaemon(True)
        t.start()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
