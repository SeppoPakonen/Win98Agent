# Import this before paramiko in any Win98 script (Python 2.5 compatible).
#
# pycrypto's RandomPool reads /dev/urandom with a plain open() in
# _randomize(), and paramiko 1.7.4 creates a RandomPool at import time. On
# Windows 98 / Cygwin that read can raise IOError even though paramiko's own
# RNG device works. paramiko stirs 32 bytes from its own device right after
# this, so tolerate the failure instead of crashing at import.
try:
    from Crypto.Util import randpool as _randpool
except ImportError:
    _randpool = None

if _randpool is not None:
    _orig_randomize = _randpool.RandomPool._randomize

    def _tolerant_randomize(self, N=0, devname="/dev/urandom"):
        try:
            _orig_randomize(self, N, devname)
        except IOError:
            self.stir_n()

    _randpool.RandomPool._randomize = _tolerant_randomize
