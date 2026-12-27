"""Exact batched KenKen over a common six-symbol alphabet."""
import posix


def batch(raw):
    powers = (1, 6, 36, 216, 1296, 7776, 46656)
    digits = range(1, 7)
    bits = (1, 2, 4, 8, 16, 32)
    cell = {b'%d %d' % (r,c): (r,c+6,r*6+c) for r in range(6) for c in range(6)}
    # All arities share the low bits of one filter per position. Even
    # with a one-digit target, five cells need 23 bytes and six need 27.
    lines = raw.splitlines()
    longest = max(map(len, lines))
    depth = 6 if longest >= 27 else 5 if longest >= 23 else 4
    whole = (1 << powers[depth]) - 1
    rows, diff, slots = [], [], []
    for i in range(depth):
        stride = powers[i]
        span = (1 << stride) - 1
        for step in powers[i+1:depth]:
            triple = span | span << step | span << (2*step)
            span = triple | triple << (3*step)
        # Decode this base-six position directly on a successful placement.
        code = b"".join(bytes([b])*stride for b in bits) * powers[depth-i-1]
        row = [whole]
        equal = [0]*i
        for bit in bits:
            row += [v ^ span for v in row]
            for j in range(i):
                equal[j] |= span & rows[j][63 ^ bit]
            span <<= stride
        rows.append(row)
        diff.append([whole ^ e for e in equal])
        slots.append({s:(r,c,x,row,code) for s,(r,c,x) in cell.items()})
    p, q = rows[:2]

    # Every connected pair shares a line. Larger cages may repeat digits.
    pairs = {}
    for a in digits:
        for b in range(a+1,7):
            both = (1 << (a-1 + 6*(b-1))) | (1 << (b-1 + 6*(a-1)))
            for t, op in ((a+b,b' +'), (a*b,b' *'), (b-a,b' -'), (b//a,b' /')):
                if op != b' /' or b % a == 0:
                    key = str(t).encode() + op
                    pairs[key] = pairs.get(key, 0) | both

    sums, products = [{} for _ in powers], [{} for _ in powers]
    sums[1] = products[1] = dict(zip(digits, bits))

    def fills(k, t, table):
        mask = 0
        prev = table[k-1]
        stride = powers[k-1]
        additive = table is sums
        for d in digits:
            if additive:
                u = t-d
                if u < k-1 or u > 6*(k-1):
                    continue
            else:
                if t % d:
                    continue
                u = t // d
                if u > stride:
                    continue
            block = prev.get(u)
            if block is None:
                block = fills(k-1,u,table)
            mask |= block << ((d-1)*stride)
        table[k][t] = mask
        return mask

    ceiling = powers[depth] + 1

    def search(used, todo):
        while todo:
            few = ceiling
            for item in todo:
                _, active, a, b, c, d, tail, places = item
                # Every pending cage has at least two cells. Start with
                # its own (often short) mask before reading wider filters.
                active = active & p[used[a] | used[b]] & q[used[c] | used[d]]
                if tail:
                    for r, col, x, row, _ in tail:
                        active &= row[used[r] | used[col]]
                size = active.bit_count()
                if size <= few:
                    if not size:
                        return False
                    few, pick, best = size, item, active
                    if size == 1:
                        break
            todo.remove(pick)
            while True:
                index = best.bit_length()-1
                few -= 1
                # Reuse the current frame for the only or last option.
                branch = used.copy() if few else used
                for r, c, x, row, code in pick[-1]:
                    bit = code[index]
                    branch[r] |= bit
                    branch[c] |= bit
                    values[x] = bit
                if not few:
                    break
                best ^= 1 << index
                if search(branch, todo.copy()):
                    return True
        return True

    left, right, third = slots[:3]
    edges = {}
    data = iter(lines)
    output = []
    chars = bytes(i.bit_length()+48 for i in range(33)) + bytes(223)
    grids = {n: bytearray((b'  '*(n-1) + b' \n')*n) for n in (4,5,6)}
    for _ in range(int(next(data))):
        n = int(next(data))
        used = [64 - (1 << n)] * 12
        values = bytearray(36)
        todo = []
        count = n*n
        while count:
            line = next(data)
            if len(line) == 5:
                r,c,x = cell[line[2:]]
                bit = 1 << (line[0]-49)
                used[r] |= bit
                used[c] |= bit
                values[x] = bit
                count -= 1
            elif len(line) <= 12:
                edge = line[-7:]
                places = edges.get(edge)
                if places is None:
                    a, b = left[edge[:3]], right[edge[4:]]
                    places = edges[edge] = a[0],a[1],b[0],b[1],(),(a,b)
                mask = pairs[line[:-8]]
                todo.append((mask.bit_count(),mask) + places)
                count -= 2
            else:
                t, op, s = line.split(b' ',2)
                k = (len(s)+1) >> 2
                count -= k
                table = sums if op == b'+' else products
                t = int(t)
                mask = table[k].get(t) or fills(k, t, table)
                a, b = left[s[:3]], right[s[4:7]]
                c = third[s[8:11]]
                if a[0] == b[0] or a[1] == b[1]:
                    mask &= diff[1][0]
                if c[0] == a[0] or c[1] == a[1]:
                    mask &= diff[2][0]
                if c[0] == b[0] or c[1] == b[1]:
                    mask &= diff[2][1]
                places = [a,b,c]
                for i in range(3,k):
                    loc = slots[i][s[4*i:4*i+3]]
                    r,col,x,row,_ = loc
                    for j,(u,v,_,_,_) in enumerate(places):
                        if r == u or col == v:
                            mask &= diff[i][j]
                    places.append(loc)
                todo.append((mask.bit_count(),mask,a[0],a[1],b[0],b[1],places[2:],places))
        # Check restrictive cages early. Break equal live counts in
        # favor of cages that have already lost more alternatives.
        todo.sort()
        search(used, todo)
        grid = grids[n]
        grid[::2] = values.translate(chars, b'\0')
        output.append(bytes(grid))
    return b''.join(output)


if __name__ == '__main__':
    src = posix.environ.get(b'MAKEFUN_INPUT_DIR', b'/input') + b'/'
    dst = posix.environ.get(b'MAKEFUN_OUTPUT_DIR', b'/output') + b'/'
    name, = posix.listdir(src)
    with open(src + name, 'rb') as f:
        answer = batch(f.read())
    with open(dst + name[:-3] + b'.out', 'wb') as f:
        f.write(answer)
    posix._exit(0)
