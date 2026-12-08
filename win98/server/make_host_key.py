#!/usr/bin/env python
# Generate the SSH host key on the Win98 machine (Python 2.5 compatible).
#
# Generating it on the 98 box means the private key never travels over the
# network. Run once:
#   python make_host_key.py host_key
import sys

import win98_compat  # must come before paramiko (see that file)
import paramiko


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("usage: make_host_key.py <output-file>\n")
        return 2
    key = paramiko.RSAKey.generate(2048)
    key.write_private_key_file(sys.argv[1])
    sys.stderr.write("wrote RSA host key to %s\n" % sys.argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
