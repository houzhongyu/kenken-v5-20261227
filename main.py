"""Solve a batch of KenKen puzzles with bit-parallel cage constraints."""
import posix


def tables(n):
    full = (1 << n) - 1
    bits = [1 << i for i in range(n)]
    digits = range(1, n + 1)
    size = [n**i for i in range(7)]
    layouts = [None] * 7

    def layout(k):
        # A tuple's bit index has base-n digits equal to its values minus
        # one, least significant cell first. Build masks for excluding any
        # subset of digits, and masks for pairs which must differ.
        whole = (1 << size[k]) - 1
        rows, diff = [], []
        for i in range(k):
            width = size[i]
            block = (1 << width) - 1
            for j in range(i + 1, k):
                unit = block
                for _ in range(n - 1):
                    block = (block << size[j]) | unit
            row = [whole]
            equal = [0] * i
            for d in bits:
                row += [v ^ block for v in row]
                for j in range(i):
                    equal[j] |= block & rows[j][full ^ d]
                block <<= width
            rows.append(row)
            diff.append([whole ^ v for v in equal])
        layouts[k] = rows, diff
        return rows, diff

    # Arithmetic ignores geometry. All two-cell cages are adjacent, so
    # their final tables can exclude equal values immediately.
    pairs = {}
    for a in digits:
        for b in range(a + 1, n + 1):
            v = (1 << (a-1 + n*(b-1))) | (1 << (b-1 + n*(a-1)))
            for t, op in ((a+b, b'+'), (a*b, b'*'), (b-a, b'-'), (b//a, b'/')):
                if op != b'/' or b % a == 0:
                    key = str(t).encode(), op
                    pairs[key] = pairs.get(key, 0) | v

    sums, products = [{} for _ in size], [{} for _ in size]
    sums[1] = products[1] = dict(zip(digits, bits))

    def fills(k, t, table):
        found = table[k].get(t)
        if found is not None:
            return found
        stride = size[k-1]
        result = 0
        for d in digits:
            if table is sums:
                u = t - d
                if u < k-1 or u > n*(k-1):
                    continue
            else:
                if t % d or t // d > stride:
                    continue
                u = t // d
            result |= fills(k-1, u, table) << ((d-1) * stride)
        table[k][t] = result
        return result

    cell = {b'%d %d' % (r,c): (r, n+c, r*n+c) for r in range(n) for c in range(n)}
    p, q = layout(2)[0]
    first = {key: (r,c,x,p) for key,(r,c,x) in cell.items()}
    second = {key: (r,c,x,q) for key,(r,c,x) in cell.items()}
    grid = bytearray((b'  ' * (n - 1) + b' \n') * n)
    chars = bytes(i.bit_length() + 48 for i in range(256))

    def solve(data):
        used = [0] * (2*n)
        values = [0] * (n*n)
        small, large = [], []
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
                continue
            t, op, s = line.split(b' ', 2)
            if len(s) == 7:
                small.append((pairs[t,op], (first[s[:3]], second[s[4:]])))
                count -= 2
                continue
            k = (len(s)+1) >> 2
            count -= k
            rows, diff = layouts[k] or layout(k)
            mask = fills(k, int(t), sums if op == b'+' else products)
            places = []
            for i in range(k):
                r,c,x = cell[s[4*i:4*i+3]]
                for j,(a,b,_,_) in enumerate(places):
                    if r == a or c == b:
                        mask &= diff[i][j]
                places.append((r,c,x,rows[i]))
            large.append((mask, places))
        small.extend(large)

        def search(u, pending):
            while pending:
                few = 100000
                for item in pending:
                    active, places = item
                    for r,c,x,row in places:
                        active &= row[u[r] | u[c]]
                    if not active:
                        return False
                    sz = active.bit_count()
                    if sz < few:
                        few, pick, best = sz, item, active
                        if sz == 1:
                            break
                pending.remove(pick)
                while best:
                    index = best.bit_length() - 1
                    best = best ^ (1 << index) if few > 1 else 0
                    # Only alternatives need a snapshot. The last one
                    # can reuse this frame and both its lists.
                    branch = u.copy() if best else u
                    for r,c,x,row in pick[1]:
                        bit = bits[index % n]
                        index //= n
                        branch[r] |= bit
                        branch[c] |= bit
                        values[x] = bit
                    if not best:
                        break
                    if search(branch, pending.copy()):
                        return True
            return True

        if search(used, small):
            grid[::2] = bytes(values).translate(chars)
            return bytes(grid)
    return solve


def batch(raw):
    data = iter(raw.splitlines())
    solvers = {}
    answer = []
    for _ in range(int(next(data))):
        n = int(next(data))
        if n not in solvers:
            solvers[n] = tables(n)
        answer.append(solvers[n](data))
    return b''.join(answer)


if __name__ == '__main__':
    src = posix.environ.get(b'MAKEFUN_INPUT_DIR', b'/input') + b'/'
    dst = posix.environ.get(b'MAKEFUN_OUTPUT_DIR', b'/output') + b'/'
    name, = posix.listdir(src)
    with open(src + name, 'rb') as f:
        answer = batch(f.read())
    with open(dst + name[:-3] + b'.out', 'wb') as f:
        f.write(answer)
    posix._exit(0)
