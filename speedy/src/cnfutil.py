"""Small CNF helpers (own code)."""
import itertools, random


class CNF:
    def __init__(self):
        self.nv = 0
        self.cl = []

    def new(self, n=1):
        r = list(range(self.nv + 1, self.nv + n + 1))
        self.nv += n
        return r if n > 1 else r[0]

    def add(self, c):
        self.cl.append(list(c))

    def xor_eq(self, ins, out=None, const=0):
        """XOR(ins) (^ out) == const, direct encoding (fine for <=8 vars)."""
        vs = list(ins) + ([out] if out is not None else [])
        n = len(vs)
        for bits in itertools.product((0, 1), repeat=n):
            if (sum(bits) & 1) != const:
                # forbid this assignment
                self.add([(-v if b else v) for v, b in zip(vs, bits)])

    def or_def(self, y, xs):
        # y <-> OR(xs)
        self.add([-y] + list(xs))
        for x in xs:
            self.add([y, -x])

    def atmost_seq(self, xs, k):
        """Sinz sequential counter: sum(xs) <= k. Returns nothing."""
        n = len(xs)
        if k >= n:
            return
        if k == 0:
            for x in xs:
                self.add([-x])
            return
        s = [[self.new() for _ in range(k)] for _ in range(n - 1)]
        self.add([-xs[0], s[0][0]])
        for j in range(1, k):
            self.add([-s[0][j]])
        for i in range(1, n - 1):
            self.add([-xs[i], s[i][0]])
            self.add([-s[i - 1][0], s[i][0]])
            for j in range(1, k):
                self.add([-xs[i], -s[i - 1][j - 1], s[i][j]])
                self.add([-s[i - 1][j], s[i][j]])
            self.add([-xs[i], -s[i - 1][k - 1]])
        self.add([-xs[n - 1], -s[n - 2][k - 1]])

    def totalizer(self, xs):
        """Unary counter outputs o[0..n-1], o[t] <-> (sum >= t+1) (both directions)."""
        def rec(lst):
            if len(lst) == 1:
                return lst
            m = len(lst) // 2
            a, b = rec(lst[:m]), rec(lst[m:])
            o = [self.new() for _ in range(len(a) + len(b))]
            for i in range(len(a) + 1):
                for j in range(len(b) + 1):
                    if i + j > 0:
                        c = [o[i + j - 1]]
                        if i: c.append(-a[i - 1])
                        if j: c.append(-b[j - 1])
                        if i or j:
                            self.add(c)
                    if i + j < len(o):
                        c = [-o[i + j]]
                        if i < len(a): c.append(a[i])
                        if j < len(b): c.append(b[j])
                        self.add(c)
            return o
        return rec(list(xs))

    def write(self, path, comments=()):
        with open(path, "w") as f:
            for c in comments:
                f.write("c " + c + "\n")
            f.write(f"p cnf {self.nv} {len(self.cl)}\n")
            for c in self.cl:
                f.write(" ".join(map(str, c)) + " 0\n")


def minimize_forbidden(nbits, allowed, tries=8, seed=1):
    """Greedy cover of the forbidden points of a Boolean function by cubes that contain only
    forbidden points. Returns list of cubes as dict{bitpos: value}. Each cube -> one clause."""
    rnd = random.Random(seed)
    allowed = set(allowed)
    forb = [p for p in range(1 << nbits) if p not in allowed]
    uncovered = set(forb)

    def cube_ok(fixed):
        free = [b for b in range(nbits) if b not in fixed]
        base = 0
        for b, v in fixed.items():
            base |= v << b
        for m in range(1 << len(free)):
            p = base
            for k, b in enumerate(free):
                if (m >> k) & 1:
                    p |= 1 << b
            if p in allowed:
                return False
        return True

    def cube_pts(fixed):
        free = [b for b in range(nbits) if b not in fixed]
        base = 0
        for b, v in fixed.items():
            base |= v << b
        for m in range(1 << len(free)):
            p = base
            for k, b in enumerate(free):
                if (m >> k) & 1:
                    p |= 1 << b
            yield p

    cubes = []
    while uncovered:
        p = next(iter(uncovered))
        best = None
        for t in range(tries):
            fixed = {b: (p >> b) & 1 for b in range(nbits)}
            order = list(range(nbits))
            rnd.shuffle(order)
            for b in order:
                v = fixed.pop(b)
                if not cube_ok(fixed):
                    fixed[b] = v
            cov = sum(1 for q in cube_pts(fixed) if q in uncovered)
            if best is None or cov > best[0]:
                best = (cov, dict(fixed))
        cubes.append(best[1])
        for q in cube_pts(best[1]):
            uncovered.discard(q)
    return cubes
