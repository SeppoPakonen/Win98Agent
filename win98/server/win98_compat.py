# Windows (non-Cygwin) Python 2.7 only: a stand-in for Crypto.Util.winrandom.
#
# paramiko 1.7.4's rng_win32 looks for Crypto.Util.winrandom. PyCrypto 2.6.1
# does not ship that module, and the one it has (Crypto.Random.OSRNG) opens
# the default key container. Windows 98 has no default container, so
# CryptAcquireContext fails with NTE_BAD_KEYSET (0x80090009), and os.urandom
# fails the same way.
#
# CRYPT_VERIFYCONTEXT needs no key container. Measured on Windows 98 SE with
# Python 2.7.9 (2026-12-10): CryptAcquireContextA(VERIFYCONTEXT) and
# CryptGenRandom both succeed. This shim does only that, and paramiko's own
# RNG check (two reads that must differ) still runs on top of it.
import sys

if sys.platform == 'win32':
    import ctypes

    _PROV_RSA_FULL = 1
    _CRYPT_VERIFYCONTEXT = 0xF0000000

    class _VerifyContextRNG(object):
        def __init__(self):
            self._advapi = ctypes.windll.advapi32
            self._handle = ctypes.c_ulong(0)
            ok = self._advapi.CryptAcquireContextA(
                ctypes.byref(self._handle), None, None,
                _PROV_RSA_FULL, _CRYPT_VERIFYCONTEXT)
            if not ok:
                raise SystemError(
                    "CryptAcquireContext(VERIFYCONTEXT) failed: %d"
                    % ctypes.GetLastError())

        def get_bytes(self, n):
            buf = ctypes.create_string_buffer(n)
            ok = self._advapi.CryptGenRandom(self._handle, n, buf)
            if not ok:
                raise SystemError("CryptGenRandom failed: %d"
                                  % ctypes.GetLastError())
            return buf.raw[:n]

    # The real extension, Crypto.Random.OSRNG.winrandom, loads fine on
    # Windows 98. Only its new() fails, so replace that one function. Python
    # 2 'from package import name' needs the attribute on the package, not
    # just a sys.modules entry, so the module is also set on Crypto.Util for
    # paramiko's lookup.
    __import__('Crypto.Random.OSRNG.winrandom')
    _winrandom = sys.modules['Crypto.Random.OSRNG.winrandom']
    _winrandom.new = _VerifyContextRNG
    __import__('Crypto.Util')
    sys.modules['Crypto.Util'].winrandom = _winrandom
    sys.modules['Crypto.Util.winrandom'] = _winrandom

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
