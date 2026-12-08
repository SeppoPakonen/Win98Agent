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
    echo yourpassword > win98sshd.passwd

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

## Options

    --host 0.0.0.0             listen address
    --port 2222                TCP port
    --user win98               user name
    --password-file FILE       first line is the password
    --host-key FILE            RSA host key (PEM)
    --shell /bin/bash          shell for interactive sessions

## Status

Not yet verified on a Windows 98 machine. The server was tested on Linux with
modern paramiko on Python 3 (exec, exit codes, stderr, wrong-password
rejection, interactive shell). The Python 2.5 / paramiko 1.7.4 / pycrypto 2.0.1
combination still needs a test on the 98 box.

Things to check first: whether `python setup.py install` completes on the
98 box, and whether the OpenSSH client negotiates with paramiko 1.7.4.
