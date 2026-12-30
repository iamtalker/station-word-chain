"""역 이름 끝말잇기의 가장 긴 사슬을 정확히 구한다.

이름 하나를 '첫 글자 -> 끝 글자' 화살표로 보면, 화살표를 한 번씩만 쓰는 가장 긴 길을 찾는 문제가 된다.
정수계획(HiGHS)으로 풀고, 사슬에서 떨어진 고리가 생기면 그 고리를 막는 조건을 더해 다시 푼다.
"""
import collections
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

HERE = Path(__file__).parent


def clean(name):
    """괄호 속 다른 이름과 끝의 '역'을 뗀다."""
    name = re.sub(r'\(.*?\)', '', name, flags=re.S)
    name = re.sub(r'\s', '', name)
    return name[:-1] if name.endswith('역') and len(name) > 2 else name


def ends(name):
    s = name.replace('4.19', '사일구')
    return s[0], s[-1]


def softened(c):
    """두음법칙으로 바꿔 말할 수 있는 글자. 력->역, 락->낙, 녀->여"""
    i = ord(c) - 0xAC00
    lead, vowel, tail = i // 588, i % 588 // 28, i % 28
    y = vowel in (2, 6, 7, 12, 17, 20)  # ㅑ ㅕ ㅖ ㅛ ㅠ ㅣ
    new = (11 if y else 2) if lead == 5 else 11 if lead == 2 and y else lead
    return chr(0xAC00 + new * 588 + vowel * 28 + tail)


def follows(last, first, soft):
    return last == first or (soft and softened(last) == first)


def longest(names, soft=False):
    """(사슬, 증명된 상한). 이름은 한 번씩만 쓴다."""
    names = sorted(set(names))
    E = [ends(n) for n in names]
    firsts, lasts = sorted({a for a, _ in E}), sorted({b for _, b in E})
    links = [(b, a) for b in lasts for a in firsts if follows(b, a, soft)]
    n, m = len(names), len(links)
    fi = {c: i for i, c in enumerate(firsts)}
    la = {c: i + len(firsts) for i, c in enumerate(lasts)}
    V = len(firsts) + len(lasts)
    # 변수: 이름(0/1), 이음(정수), 시작 글자(0/1), 끝 글자(0/1)
    N = n + m + len(firsts) + len(lasts)
    A = lil_matrix((V + 2, N))
    for j, (a, b) in enumerate(E):
        A[fi[a], j] -= 1; A[la[b], j] += 1
    for j, (b, a) in enumerate(links):
        A[la[b], n + j] -= 1; A[fi[a], n + j] += 1
    for i in range(len(firsts)):
        A[i, n + m + i] = 1; A[V, n + m + i] = 1
    for i in range(len(lasts)):
        A[len(firsts) + i, n + m + len(firsts) + i] = -1; A[V + 1, n + m + len(firsts) + i] = 1
    rhs = np.r_[np.zeros(V), 1, 1]
    cons = [LinearConstraint(A.tocsr(), rhs, rhs)]
    cost = np.r_[-np.ones(n), np.zeros(N - n)]
    ub = np.r_[np.ones(n), np.full(m, n), np.ones(N - n - m)]
    while True:
        r = milp(cost, constraints=cons, bounds=Bounds(0, ub), integrality=np.ones(N), options={'mip_rel_gap': 0})
        x = np.rint(r.x).astype(int)
        arcs = [(fi[E[j][0]], la[E[j][1]], j) for j in range(n) if x[j]]
        arcs += [(la[b], fi[a], None) for j, (b, a) in enumerate(links) for _ in range(x[n + j])]
        start = int(np.argmax(x[n + m:n + m + len(firsts)]))
        adj = collections.defaultdict(set)
        for a, b, _ in arcs:
            adj[a].add(b); adj[b].add(a)
        seen, stack = {start}, [start]
        while stack:
            for w in adj[stack.pop()] - seen:
                seen.add(w); stack.append(w)
        rest = {a for a, _, _ in arcs} - seen
        if not rest:
            return [names[j] for j in euler(arcs, start) if j is not None], round(-r.mip_dual_bound)
        while rest:  # 떨어진 덩어리마다: 안의 이름을 쓰려면 밖에서 들어오거나 거기서 시작해야 한다
            comp, stack = set(), [rest.pop()]
            while stack:
                v = stack.pop()
                if v not in comp:
                    comp.add(v); stack += adj[v] - comp
            rest -= comp
            enter = np.zeros(N)
            for j, (a, b) in enumerate(E):
                if fi[a] not in comp and la[b] in comp: enter[j] = n
            for j, (b, a) in enumerate(links):
                if la[b] not in comp and fi[a] in comp: enter[n + j] = n
            for i in range(len(firsts)):
                if i in comp: enter[n + m + i] = n
            inside = [j for j, (a, b) in enumerate(E) if fi[a] in comp and la[b] in comp]
            row = enter.copy(); row[inside] -= 1
            cons.append(LinearConstraint(row, 0, np.inf))


def euler(arcs, start):
    out = collections.defaultdict(list)
    for a, b, j in arcs:
        out[a].append((b, j))
    stack, path = [(start, None)], []
    while stack:
        v = stack[-1][0]
        if out[v]:
            stack.append(out[v].pop())
        else:
            path.append(stack.pop()[1])
    return path[::-1]


def load():
    import openpyxl
    rows = list(openpyxl.load_workbook(HERE / 'work/stations.xlsx', read_only=True).active.iter_rows(values_only=True))
    lines = collections.defaultdict(set)
    for r in rows[1:]:
        if r[1]:
            lines[clean(str(r[1]))].add(r[3])
    return {k: sorted(v) for k, v in sorted(lines.items())}


if __name__ == '__main__':
    L = load()
    out = {'names': L}
    for key, soft in (('plain', False), ('soft', True)):
        c, bound = longest(L, soft)
        assert all(follows(ends(a)[1], ends(b)[0], soft) for a, b in zip(c, c[1:])) and len(set(c)) == len(c) == bound
        out[key] = c
        print(key, len(L), len(c), bound, ' → '.join(c))
    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data/result.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
