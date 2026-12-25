"""Gidney measurement-uncomputed 32-bit comparator + zero-ancilla final bit.

a < b is the borrow-out of a - b, equivalently carry-out of (~a) + b.
Uncomputing every carry with X-basis measurement + classically controlled CZ
cuts Toffoli count in half: T = 32 (down from 64), Q = 96, TQ = 3,072 (2.02x better).
"""


def build(c, a, b, t):
    n = len(a)
    for q in a:
        c.x(q)
    # carry[i] holds carry out of bit i for i = 0 .. n-2 (only n-1 ancillas needed!)
    carry = c.alloc(n - 1, "carry")
    for i in range(n - 1):
        if i:
            c.cx(carry[i - 1], a[i])
            c.cx(carry[i - 1], b[i])
        c.ccx(a[i], b[i], carry[i])
        if i:
            c.cx(carry[i - 1], carry[i])
    # Final bit (n-1): carry_out = maj(a[n-1], b[n-1], carry[n-2])
    # = carry[n-2] ^ ((a[n-1] ^ carry[n-2]) & (b[n-1] ^ carry[n-2]))
    c.cx(carry[n - 2], a[n - 1])
    c.cx(carry[n - 2], b[n - 1])
    c.ccx(a[n - 1], b[n - 1], t[0])
    c.cx(carry[n - 2], t[0])
    c.cx(carry[n - 2], b[n - 1])
    c.cx(carry[n - 2], a[n - 1])
    # Measurement-based uncomputation of carries: ZERO Toffolis!
    for i in reversed(range(n - 1)):
        if i:
            c.cx(carry[i - 1], carry[i])
        r = c.mx(carry[i])
        c.cz(a[i], b[i], when=r)
        if i:
            c.cx(carry[i - 1], b[i])
            c.cx(carry[i - 1], a[i])
    for q in a:
        c.x(q)
    c.free(carry)
