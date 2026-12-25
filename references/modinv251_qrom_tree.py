"""Pure 8-bit Binary-Tree QROM with measurement uncomputation (exact 1 Toffoli per leaf pair!)."""
P = 251

def build(c, x, y):
    tbl = [0] * 256
    for v in range(1, P):
        tbl[v] = pow(v, -1, P)

    # Only 7 ancillas total (depths 1..7) -> Q = 8 + 8 + 7 = 23!
    tree = c.alloc(7, "tree")
    bits = [x[7], x[6], x[5], x[4], x[3], x[2], x[1], x[0]]

    def emit_val(v, ctrl_q):
        val = tbl[v]
        if val:
            for j in range(8):
                if (val >> j) & 1:
                    c.cx(ctrl_q, y[j])

    def recurse(depth, prefix, parent_q):
        if (prefix << (8 - depth)) >= P:
            return
        b = bits[depth]
        child_q = tree[depth - 1]
        c.ccx(parent_q, b, child_q)
        if depth == 7:
            emit_val(prefix * 2 + 1, child_q)
            c.cx(parent_q, child_q)
            emit_val(prefix * 2, child_q)
            c.cx(parent_q, child_q)
        else:
            recurse(depth + 1, prefix * 2 + 1, child_q)
            c.cx(parent_q, child_q)
            recurse(depth + 1, prefix * 2, child_q)
            c.cx(parent_q, child_q)
        r = c.mx(child_q)
        c.cz(parent_q, b, when=r)

    recurse(1, 1, x[7])
    c.x(x[7])
    recurse(1, 0, x[7])
    c.x(x[7])
    c.free(*tree)
