"""Exact batched KenKen over a common six-symbol alphabet."""
import posix


def batch(raw):
    powers = (1, 6, 36, 216, 1296, 7776, 46656)
    digits = range(1, 7)
    bits = (1, 2, 4, 8, 16, 32)
    cell = {b'%d %d' % (r,c): (r,c+6,r*6+c) for r in range(6) for c in range(6)}
    layouts = [None]*7

    def layout(k):
        # In bit index j, base-six digit i names cell i's value minus one.
        # Each position has 64 possible sets of forbidden digits.
        whole = (1 << powers[k]) - 1
        rows, diff, slots = [], [], []
        for i in range(k):
            width = powers[i]
            block = (1 << width) - 1
            for j in range(i+1,k):
                step = powers[j]
                triple = block | block << step | block << (2*step)
                block = triple | triple << (3*step)
            row, equal = [whole], [0]*i
            for d in bits:
                row += [v ^ block for v in row]
                for j in range(i):
                    equal[j] |= block & rows[j][63 ^ d]
                block <<= width
            rows.append(row)
            diff.append([whole ^ x for x in equal])
            slots.append({s: (r,c,x,row) for s,(r,c,x) in cell.items()})
        layouts[k] = slots, diff
        return slots, diff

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
    sums[1] = products[1] = dict(zip(digits,bits))

    def fills(k, t, table):
        hit = table[k].get(t)
        if hit is not None:
            return hit
        mask = 0
        stride = powers[k-1]
        for d in digits:
            if table is sums:
                u = t-d
                if u < k-1 or u > 6*(k-1):
                    continue
            else:
                if t % d or t // d > stride:
                    continue
                u = t // d
            mask |= fills(k-1, u, table) << ((d-1)*stride)
        table[k][t] = mask
        return mask

    def search(used, todo):
        while todo:
            few = 46657
            for item in todo:
                active, places = item
                for r,c,x,row in places:
                    active &= row[used[r] | used[c]]
                if not active:
                    return False
                size = active.bit_count()
                if size < few:
                    few, pick, best = size, item, active
                    if size == 1:
                        break
            todo.remove(pick)
            while best:
                index = best.bit_length()-1
                best = best ^ (1 << index) if few > 1 else 0
                # Reuse the current frame for the only or last option.
                branch = used.copy() if best else used
                for r,c,x,row in pick[1]:
                    bit = bits[index % 6]
                    index //= 6
                    branch[r] |= bit
                    branch[c] |= bit
                    values[x] = bit
                if not best:
                    break
                if search(branch, todo.copy()):
                    return True
        return True

    # Short tuples use the low bits of a four-cell filter.
    layouts[3] = layout(4)
    left, right = layouts[4][0][:2]
    edges = {}
    data = iter(raw.splitlines())
    output = []
    chars = bytes(i.bit_length()+48 for i in range(33)) + bytes(223)
    grids = {n: bytearray((b'  '*(n-1) + b' \n')*n) for n in (4,5,6)}
    for _ in range(int(next(data))):
        n = int(next(data))
        used = [64 - (1 << n)] * 12
        values = bytearray(36)
        todo, large = [], []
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
                    places = edges[edge] = left[edge[:3]], right[edge[4:]]
                todo.append((pairs[line[:-8]], places))
                count -= 2
            else:
                t, op, s = line.split(b' ',2)
                k = (len(s)+1) >> 2
                count -= k
                slots, diff = layouts[k] or layout(k)
                mask = fills(k, int(t), sums if op == b'+' else products)
                places = []
                for i in range(k):
                    loc = slots[i][s[4*i:4*i+3]]
                    r,c,x,row = loc
                    for j,(a,b,_,_) in enumerate(places):
                        if r == a or c == b:
                            mask &= diff[i][j]
                    places.append(loc)
                large.append((mask, places))
        todo.extend(large)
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
