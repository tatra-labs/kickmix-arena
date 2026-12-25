"""Measurement-uncomputed Gidney on-the-fly controlled multiply-accumulate (madd16).

Key optimizations over baseline (T=1,264, Q=127, TQ=160,528):
1. On-the-fly single-qubit AND for each bit of (b[i] & a[j]) immediately uncomputed
   with X-basis measurement + CZ — eliminates the entire 32-qubit `tmp` register!
2. Half-adder chain above bit 15 (since `a` is only 16 bits wide, upper bits of
   shifted `a` are 0 -> only 1 Toffoli per carry propagation instead of full adder!).
3. Gidney measurement-based carry uncomputation: ZERO Toffolis for all uncomputation!
"""


def ctrl_add_inplace(c, ctrl, a, y):
    """y <- y + (ctrl ? a : 0) mod 2^len(y), where len(a) <= len(y)."""
    na = len(a)
    ny = len(y)
    if ny == 1:
        c.ccx(ctrl, a[0], y[0])
        return
    # We need carries for bits 0 .. ny-2
    carry = c.alloc(ny - 1, "carry")
    prod = c.alloc(min(na, ny - 1), "prod")

    # Bit 0: sum = y[0] ^ (ctrl & a[0]), carry[0] = y[0] & (ctrl & a[0])
    c.ccx(ctrl, a[0], prod[0])
    c.ccx(prod[0], y[0], carry[0])

    # Bits 1 .. min(na, ny-1) - 1: full adder with prod[j] = ctrl & a[j]
    hi_full = min(na, ny - 1)
    for j in range(1, hi_full):
        c.ccx(ctrl, a[j], prod[j])
        c.cx(carry[j - 1], prod[j])
        c.cx(carry[j - 1], y[j])
        c.ccx(prod[j], y[j], carry[j])
        c.cx(carry[j - 1], carry[j])

    # Upper bits hi_full .. ny-2: a[j] == 0, so half-adder: carry[j] = carry[j-1] & y[j]!
    for j in range(hi_full, ny - 1):
        c.ccx(carry[j - 1], y[j], carry[j])

    # Final MSB bit (ny - 1): no carry out needed!
    c.cx(carry[ny - 2], y[ny - 1])
    if ny - 1 < na:
        c.ccx(ctrl, a[ny - 1], y[ny - 1])

    # Uncompute upper half-adder carries via measurement (0 Toffolis!) and update y[j]
    for j in reversed(range(hi_full, ny - 1)):
        r = c.mx(carry[j])
        c.cz(carry[j - 1], y[j], when=r)
        c.cx(carry[j - 1], y[j])

    # Uncompute full-adder carries & prod via measurement (0 Toffolis!) and update y[j]
    for j in reversed(range(1, hi_full)):
        c.cx(carry[j - 1], carry[j])
        r = c.mx(carry[j])
        c.cz(prod[j], y[j], when=r)
        c.cx(carry[j - 1], prod[j])
        c.cx(prod[j], y[j])
        rp = c.mx(prod[j])
        c.cz(ctrl, a[j], when=rp)

    # Bit 0 uncomputation (0 Toffolis!)
    r0 = c.mx(carry[0])
    c.cz(prod[0], y[0], when=r0)
    c.cx(prod[0], y[0])
    rp0 = c.mx(prod[0])
    c.cz(ctrl, a[0], when=rp0)

    c.free(prod)
    c.free(carry)


def build(c, a, b, p):
    n = len(a)
    for i in range(n):
        ctrl_add_inplace(c, b[i], a, p[i:])
