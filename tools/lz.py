"""LZSS as used by the game (Okumura: 4 KB ring, start 0xFEE, matches 3..18, flag bits LSB first)."""

def unpack(d, pos=0, end=None, limit=None):
    """-> (data, position after the last byte used)"""
    end = len(d) if end is None else end
    out = bytearray()
    ring = bytearray(4096); r = 0xFEE
    while pos < end:
        flags = d[pos]; pos += 1
        for b in range(8):
            if pos >= end or (limit is not None and len(out) >= limit):
                return bytes(out), pos
            if flags >> b & 1:
                c = d[pos]; pos += 1
                out.append(c); ring[r] = c; r = (r + 1) & 4095
            else:
                if pos + 1 >= end: return bytes(out), end
                i = d[pos] | (d[pos + 1] & 0xF0) << 4; n = (d[pos + 1] & 15) + 3; pos += 2
                for k in range(n):
                    c = ring[(i + k) & 4095]
                    out.append(c); ring[r] = c; r = (r + 1) & 4095
    return bytes(out), pos

def unpack_blocks(d, off):
    """LZDATALOAD blob: 1 KB slots {u32 slots left, u16 used (with this 8-byte header), u16 output, data};
    the data of all slots is one continuous LZSS stream."""
    import struct
    n = struct.unpack_from("<I", d, off)[0]
    s = bytearray(); total = 0
    for k in range(n):
        p = off + 1024 * k
        m, c, u = struct.unpack_from("<IHH", d, p)
        assert m == n - k, (hex(off), k, m, n)
        s += d[p + 8:p + c]; total += u
    o, _ = unpack(bytes(s))
    assert len(o) == total, (hex(off), len(o), total)
    return o

def unpack_file(d, off):
    """SET_BG picture: u32 compressed size, then one LZSS stream."""
    import struct
    c = struct.unpack_from("<I", d, off)[0]
    return unpack(d, off + 4, off + 4 + c)[0]

def tokens(d, off):
    """original tokens of a blob: list of slots, each a list of (output position, source position or None, length)"""
    import struct
    n = struct.unpack_from("<I", d, off)[0]; pos = 0; slots = []
    for k in range(n):
        p = off + 1024 * k; _, c, _ = struct.unpack_from("<IHH", d, p); e = p + c; p += 8; t = []
        while p < e:
            f = d[p]; p += 1
            for b in range(8):
                if p >= e: break
                if f >> b & 1: t.append((pos, None, 1)); p += 1; pos += 1
                else:
                    i = d[p] | (d[p + 1] & 0xF0) << 4; ln = (d[p + 1] & 15) + 3; p += 2
                    dist = (0xFEE + pos - i) & 4095 or 4096
                    t.append((pos, pos - dist, ln)); pos += ln
        slots.append(t)
    return slots

def match(new, pos, end):
    """longest earlier copy (3..18 bytes, within 4096, never before the start)"""
    lo = max(0, pos - 4096); mx = min(18, end - pos)
    if mx < 3: return None, 1
    best = None; n = 3
    while n <= mx:
        j = new.rfind(new[pos:pos + n], lo, pos + n - 1)
        if j < 0: break
        while n < mx and new[j + n] == new[pos + n]: n += 1
        best = (j, n); n += 1
    return best or (None, 1)

def best_parse(new):
    """smallest token list (9 bits a literal, 17 a copy): longest match everywhere, then the cheapest path"""
    end = len(new); M = [(None, 1)] * end; pos = 0
    while pos < end:
        j, n = match(new, pos, end); M[pos] = (j, n)
        pos += 1
    cost = [0] * (end + 19); pick = [None] * end
    for p in range(end - 1, -1, -1):
        c, w = cost[p + 1] + 9, (None, 1); j, n = M[p]
        if j is not None:
            for ln in range(3, n + 1):
                if cost[p + ln] + 17 <= c: c, w = cost[p + ln] + 17, (j, ln)
        cost[p] = c; pick[p] = w
    t = []; p = 0
    while p < end: t.append((p, *pick[p])); p += pick[p][1]
    return t

def repack(d, off, new, best=False):
    """rebuild a blob for changed data in the same number of CD sectors; tokens still valid are kept"""
    import struct
    slots = tokens(d, off); n = len(slots); old = {t[0]: t for s in slots for t in s}
    end = len(new); toks = best_parse(new) if best else []; pos = end if best else 0
    while pos < end:
        t = old.get(pos); use = None
        if t and pos + t[2] <= end:
            if t[1] is not None and t[1] >= 0 and all(new[t[1] + k] == new[pos + k] for k in (0, t[2] - 1)) and \
                    (new[t[1]:t[1] + t[2]] == new[pos:pos + t[2]]): use = (t[1], t[2])
        if use is None:
            use = match(new, pos, end)
            if use[0] is not None and use[1] < 18:             # lazy step: a longer copy one byte later?
                nx = match(new, pos + 1, end)
                if nx[1] > use[1] + 1: use = (None, 1)
        toks.append((pos, *use)); pos += use[1]
    # groups of 8 tokens -> bytes
    groups = []
    for i in range(0, len(toks), 8):
        f = 0; b = bytearray(1); o = 0
        for k, (p, s, ln) in enumerate(toks[i:i + 8]):
            if s is None: f |= 1 << k; b.append(new[p])
            else:
                r = (0xFEE + s) & 4095; b += bytes((r & 255, (r >> 8) << 4 | ln - 3))
            o += ln
        b[0] = f; groups.append((bytes(b), o))
    # fill slots like the original tool: at most 1016 bytes and 5120 bytes of output (+ the last group) a slot
    # (the game unpacks one slot at a time while the CD delivers it); the lowest limit that fits spreads the work
    def fill(cap):
        out = []; gi = 0
        while gi < len(groups):
            room = n - len(out); buf = []; size = o = 0
            while gi < len(groups) and size + len(groups[gi][0]) <= 1016 and (not buf or o < cap):
                if buf and len(groups) - gi < room: break       # leave a group for each slot still to come
                buf.append(groups[gi][0]); size += len(groups[gi][0]); o += groups[gi][1]; gi += 1
            out.append((b"".join(buf), o))
        return out
    lo, hi = 1, 5120
    if len(fill(hi)) > n and n & 1: n += 1     # the sector's unused second half
    if len(fill(hi)) > n: raise ValueError(f"needs {len(fill(hi))} slots, has {n}")
    while lo < hi:
        mid = (lo + hi) // 2
        if len(fill(mid)) <= n: hi = mid
        else: lo = mid + 1
    F = fill(lo); assert len(F) == n, (len(F), n)
    return b"".join(struct.pack("<IHH", n - k, len(b) + 8, o) + b.ljust(1016, b"\0") for k, (b, o) in enumerate(F))

def repack_near(d, off, new):
    """like repack, but every slot that is still right stays byte for byte as it was (small patch): only the slots around a
    change are packed again, in the same number of slots. -> bytes, or ValueError if that does not fit"""
    import struct
    slots = tokens(d, off); n = len(slots); Z = bytes(4096) + new; H = 4096       # before the start the ring holds zeros
    old = unpack_blocks(d, off); assert len(old) == len(new)
    start = [s[0][0] for s in slots] + [len(new)]
    raw = [d[off + 1024 * k:off + 1024 * k + 1024] for k in range(n)]
    def right(k):
        if old[start[k]:start[k + 1]] != new[start[k]:start[k + 1]]: return False
        return all(j is None or Z[H + j:H + j + ln] == Z[H + p:H + p + ln] for p, j, ln in slots[k])
    ok = [right(k) for k in range(n)]; out = list(raw); k = 0
    def groups_of(a, b):
        M = {p: match(new, p, b) for p in range(a, b)}; cost = {b: 0}; pick = {}
        for p in range(b - 1, a - 1, -1):
            c, w = cost[p + 1] + 9, (None, 1); j, m = M[p]
            if j is not None:
                for ln in range(3, m + 1):
                    if cost[p + ln] + 17 <= c: c, w = cost[p + ln] + 17, (j, ln)
            cost[p] = c; pick[p] = w
        t = []; p = a
        while p < b: t.append((p, *pick[p])); p += pick[p][1]
        x = 0
        while b < len(new) and len(t) % 8:                          # only the very last group of a blob may be short:
            while x < len(t) and (t[x][1] is None or t[x][2] < 4): x += 1      # split copies until the group is full
            if x == len(t): raise ValueError("cannot fill the group")
            q, j, ln = t[x]; t[x:x + 1] = [(q, None, 1), (q + 1, j + 1, ln - 1)]; x += 1
        g = []
        for i in range(0, len(t), 8):
            f = 0; q = bytearray(1); o = 0
            for x, (p, s, ln) in enumerate(t[i:i + 8]):
                if s is None: f |= 1 << x; q.append(new[p])
                else: r = (0xFEE + s) & 4095; q += bytes((r & 255, (r >> 8) << 4 | ln - 3))
                o += ln
            q[0] = f; g.append((bytes(q), o))
        return g
    def fill(g, m, cap):
        o = []; i = 0
        while i < len(g):
            room = m - len(o); b = []; size = u = 0
            while i < len(g) and size + len(g[i][0]) <= 1016 and (not b or u < cap):
                if b and len(g) - i < room: break
                b.append(g[i][0]); size += len(g[i][0]); u += g[i][1]; i += 1
            o.append((b"".join(b), u))
        return o
    while k < n:
        if ok[k]: k += 1; continue
        a = k; b = k + 1
        while b < n and not ok[b]: b += 1
        while True:                                                # widen over good neighbours until it fits
            g = groups_of(start[a], start[b]); m = b - a
            if len(g) >= m and len(fill(g, m, 5120)) <= m: break
            if b < n: b += 1
            elif a > 0 and not (a and out[a - 1] != raw[a - 1]): a -= 1
            else: raise ValueError("does not fit")
            while b < n and not ok[b]: b += 1
        lo, hi = 1, 5120
        while lo < hi:
            mid = (lo + hi) // 2
            if len(fill(g, m, mid)) <= m: hi = mid
            else: lo = mid + 1
        F = fill(g, m, lo); assert len(F) == m
        # the original's sizes in the slot headers are only right in total (the game does not read them): keep that total
        want = sum(struct.unpack_from("<H", raw[x], 6)[0] for x in range(a, b)); F[-1] = (F[-1][0], F[-1][1] + want - sum(u for _, u in F))
        assert 0 < F[-1][1] < 65536
        for x, (q, u) in enumerate(F): out[a + x] = struct.pack("<IHH", n - a - x, len(q) + 8, u) + q.ljust(1016, b"\0")
        k = b
    z = b"".join(out); assert unpack_blocks(z, 0) == new
    return z
