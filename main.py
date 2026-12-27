"""Exact KenKen using base-six prefixes and arithmetic completion."""
import posix


def batch(raw):
    powers = (1, 6, 36, 216, 1296, 7776, 46656)
    digits = range(1, 7)
    bits = (1, 2, 4, 8, 16, 32)
    cell = {b'%d %d' % (r,c): (r,c+6,r*6+c) for r in range(6) for c in range(6)}
    # Only six-cell lines can reach 27 bytes (the other targets are
    # at most 6**5). Keep at least four explicit positions per table.
    lines = raw.splitlines()
    depth = 5 if max(map(len,lines)) >= 27 else 4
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

    # Construct prefix masks bottom-up from the six one-letter words.
    # The keys at each depth classify words by sum and product.
    tables = [{}, {}]
    plus = times = dict(zip(digits,bits))
    for stride in powers[1:depth]:
        sums, products = {}, {}
        for d in digits:
            shift = (d-1)*stride
            for t,m in plus.items():
                sums[t+d] = sums.get(t+d,0) | (m << shift)
            for t,m in times.items():
                products[t*d] = products.get(t*d,0) | (m << shift)
        plus,times = sums,products
        tables.append({b'+':plus,b'*':times})

    pairs = {}
    for op, bins in tables[2].items():
        for t, m in bins.items():
            pairs[b'%d '%t + op] = m & diff[1][0]
    for a in digits:
        for b in range(a+1,7):
            both = (1 << (a-1 + 6*(b-1))) | (1 << (b-1 + 6*(a-1)))
            key = b'%d -'%(b-a)
            pairs[key] = pairs.get(key,0) | both
            if not b%a:
                key = b'%d /'%(b//a)
                pairs[key] = pairs.get(key,0) | both

    ceiling = powers[depth]+1

    class Pivot:
        # Each prefix determines a unique final digit. Its bit vanishes
        # from exactly one of the six single-digit exclusion masks.
        def __init__(self,masks):
            self.masks = masks

        def __getitem__(self,index):
            target = 1 << index
            bit = 1
            while self.masks[bit] & target:
                bit <<= 1
            return bit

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
    pair_types = {key:(m.bit_count(),m) for key,m in pairs.items()}
    edges = {}
    data = iter(lines[1:])
    output = []
    chars = bytes(i.bit_length()+48 for i in range(33)) + bytes(223)
    grids = {n: bytearray((b'  '*(n-1) + b' \n')*n) for n in (4,5,6)}
    for header in data:
        n = header[0]-48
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
                todo.append(pair_types[line[:-8]] + places)
                count -= 2
            else:
                t, op, s = line.split(b' ',2)
                k = (len(s)+1) >> 2
                count -= k
                t = int(t)
                mask = tables[k][op][t] if k <= depth else whole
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
                    if i == depth:
                        break
                    loc = slots[i][s[4*i:4*i+3]]
                    r,col,x,row,_ = loc
                    for j,(u,v,_,_,_) in enumerate(places):
                        if r == u or col == v:
                            mask &= diff[i][j]
                    places.append(loc)
                if k > depth:
                    # Given a prefix and target there is at most one last digit.
                    r,col,x = cell[s[-3:]]
                    masks = [0]
                    different = [row for u,v,_,row,_ in places if u==r or v==col]
                    for d,bit in zip(digits,bits):
                        m = plus.get(t-d,0) if op==b'+' else (0 if t%d else times.get(t//d,0))
                        for row in different:
                            m &= row[bit]
                        masks += [v | m for v in masks]
                    # Reverse from allowed subsets to used subsets.
                    mask &= masks[-1]
                    masks.reverse()
                    places.append((r,col,x,masks,Pivot(masks)))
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
