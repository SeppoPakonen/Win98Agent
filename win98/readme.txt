WIN98 PYTHON SSH SERVER - SETUP
===============================

Server address (Linux side, this file server):
    http://192.168.1.106:8000/

Files to download with Internet Explorer 5 (Save Target As)
into C:\win98agent\ :
    win98_sshd.py
    win98_compat.py
    make_host_key.py
    paramiko-1.7.4.tar.gz
    readme.txt


1. INSTALL CYGWIN PYTHON
------------------------
Run:  setup-legacy.exe -X

On the connection page choose:  Proxy settings from IE5
(NOT "Direct Connection", or the installer gets stuck.)

Select these packages:
    python
    python-crypto
Finish the install (default C:\cygwin).


2. DOWNLOAD THE FILES
---------------------
Open http://192.168.1.106:8000/ in IE5 and save each file above
into C:\win98agent\ .


3. INSTALL PARAMIKO
-------------------
Open the Cygwin bash shell and run:

    cd /cygdrive/c/win98agent
    tar xzf paramiko-1.7.4.tar.gz
    cd paramiko-1.7.4
    python setup.py install
    cd ..


4. MAKE HOST KEY AND PASSWORD
-----------------------------
    python make_host_key.py host_key
    echo yourpassword > win98sshd.passwd   (run in Cygwin bash, not COMMAND.COM)

Use a real password. The file is plain text, so keep this on the
home network only.


5. START THE SERVER
-------------------
    python win98_sshd.py --port 2222 --password-file win98sshd.passwd --host-key host_key

Leave this window open. The server listens on port 2222.


6. CONNECT FROM LINUX
---------------------
Find the Win98 machine's IP with:  winipcfg

Then on the Linux box:
    ssh -p 2222 win98@<98-machine-ip>

If ssh refuses to connect, add the legacy algorithm options:
    ssh -p 2222 -o KexAlgorithms=+diffie-hellman-group1-sha1 -o HostKeyAlgorithms=+ssh-rsa -o Ciphers=+aes128-cbc,3des-cbc -o MACs=+hmac-sha1 win98@<98-machine-ip>


OPTIONS FOR win98_sshd.py
-------------------------
    --port 2222              TCP port
    --user win98             user name
    --password-file FILE     first line is the password
    --host-key FILE          RSA host key
    --shell /bin/bash        shell for interactive sessions
