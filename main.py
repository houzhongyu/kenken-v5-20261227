"""Batch KenKen, with one bit for each possible filling of a cage."""
import posix


def tables(n):
    full = (1 << n) - 1
    digits = range(1, n + 1)
    bits = [1 << i for i in range(n)]
    subsets = [[i for i, b in enumerate(bits) if b & d] for d in range(full + 1)]
    sizes = [n ** k for k in range(7)]
    slots = {}
    distinct = {}
    relations = {}

    def masks(k):
        # Position i advances every n**i bits, for n**k tuples in total.
        rows = []
        whole = (1 << sizes[k]) - 1
        for i in range(k):
            width = sizes[i]
            block = whole // ((1 << (n * width)) - 1) * ((1 << width) - 1)
            single = [block << (width * j) for j in range(n)]
            row = [0]
            for b in single:
                row += [v | b for v in row]
            rows.append(row)
            for j in range(i):
                distinct[k, i, j] = whole ^ sum(a & rows[j][b] for a, b in zip(single, bits))
        slots[k] = rows
        return rows

    def relation(k, op, t):
        key = k, op, t
        if key in relations:
            return relations[key]
        if k == 1:
            return 1 << (t - 1) if 1 <= t <= n else 0
        stride = sizes[k - 1]
        if op == 43:
            r = sum(relation(k - 1, op, t - d) << ((d - 1) * stride)
                    for d in digits if d < t <= d + n * (k - 1))
        elif op == 42:
            r = sum(relation(k - 1, op, t // d) << ((d - 1) * stride)
                    for d in digits if t % d == 0)
        else:
            r = 0
            for a in digits:
                b = a + t if op == 45 else a * t
                if b <= n:
                    r |= (1 << (a - 1 + n * (b - 1))) | (1 << (b - 1 + n * (a - 1)))
        relations[key] = r
        return r

    lines = [list(range(i, i + n)) for i in range(0, n*n, n)]
    lines += [list(range(i, n*n, n)) for i in range(n)]
    peers = [lines[i // n] + lines[n + i % n] for i in range(n*n)]
    coords = {48 + i: i * n - 48 for i in range(n)}

    def solve(data):
        board = [full] * (n*n)
        which = [0] * (n*n)
        cages = []
        fixed = []
        count = n*n
        while count:
            line = next(data)
            if len(line) == 5:
                x = coords[line[2]] + line[4]
                board[x] = 1 << (line[0] - 49)
                fixed.append(x)
                count -= 1
                continue
            split = line.index(32)
            t = int(line[:split])
            op = line[split + 1]
            cells = [coords[a] + b for a, b in zip(line[split+3::4], line[split+5::4])]
            k = len(cells)
            count -= k
            rows = slots.get(k) or masks(k)
            r = relation(k, op, t)
            for i, x in enumerate(cells):
                which[x] = len(cages)
                for j in range(i):
                    if cells[j] in peers[x]:
                        r &= distinct[k, i, j]
            cages.append((r, list(zip(cells, rows))))

        def dfs(dom, singles, todo):
            while singles or todo:
                while singles:
                    x = singles.pop()
                    v = dom[x]
                    for y in peers[x]:
                        if y != x and dom[y] & v:
                            d = dom[y] ^ v
                            if not d:
                                return
                            dom[y] = d
                            todo.add(which[y])
                            if not d & (d - 1):
                                singles.append(y)
                if todo:
                    active, places = cages[todo.pop()]
                    for x, row in places:
                        active &= row[dom[x]]
                    if not active:
                        return
                    for x, row in places:
                        old = dom[x]
                        if old & (old - 1):
                            d = old
                            for i in subsets[old]:
                                b = bits[i]
                                if not active & row[b]:
                                    d ^= b
                            if d != old:
                                dom[x] = d
                                if not d & (d - 1):
                                    singles.append(x)
            best = n + 1
            for x, d in enumerate(dom):
                if d & (d - 1) and d.bit_count() < best:
                    best = d.bit_count()
                    choice = x
                    if best == 2:
                        break
            if best > n:
                return dom
            d = dom[choice]
            while d:
                b = d & -d
                d ^= b
                trial = dom.copy()
                trial[choice] = b
                result = dfs(trial, [choice], {which[choice]})
                if result:
                    return result

        return dfs(board, fixed, set(range(len(cages))))
    return solve


def batch(raw):
    data = iter(raw.splitlines())
    solvers = {}
    answer = []
    for _ in range(int(next(data))):
        n = int(next(data))
        if n not in solvers:
            solvers[n] = tables(n)
        grid = solvers[n](data)
        answer.append(b' '.join(str(v.bit_length()).encode() for v in grid))
    return b'\n'.join(answer) + b'\n'


if __name__ == '__main__':
    src = posix.environ.get(b'MAKEFUN_INPUT_DIR', b'/input') + b'/'
    dst = posix.environ.get(b'MAKEFUN_OUTPUT_DIR', b'/output') + b'/'
    name, = posix.listdir(src)
    with open(src + name, 'rb') as f:
        answer = batch(f.read())
    with open(dst + name[:-3] + b'.out', 'wb') as f:
        f.write(answer)
