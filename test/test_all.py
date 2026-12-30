import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import solve

D = json.loads((ROOT / 'data/result.json').read_text(encoding='utf-8'))


def brute(names, soft):
    E = [solve.ends(n) for n in names]

    def go(last, used):
        return max([1 + go(b, used | 1 << j) for j, (a, b) in enumerate(E) if not used >> j & 1 and (last is None or solve.follows(last, a, soft))], default=0)
    return go(None, 0)


class Test(unittest.TestCase):
    def test_same_as_trying_everything(self):
        rnd = random.Random(7)
        for k in range(60):
            soft = k % 2 == 1
            pool = '가나다라마' if not soft else '력역락낙가'
            names = sorted({rnd.choice(pool) + str(i) + rnd.choice(pool) for i in range(8)})
            got, bound = solve.longest(names, soft)
            self.assertEqual((len(got), bound), (brute(names, soft),) * 2, names)

    def test_chains_are_legal(self):
        for key, soft, n in (('plain', False, 227), ('soft', True, 255)):
            c = D[key]
            self.assertEqual((len(c), len(set(c))), (n, n))
            self.assertTrue(set(c) <= set(D['names']))
            self.assertTrue(all(solve.follows(a[-1], solve.ends(b)[0], soft) for a, b in zip(c, c[1:])))

    def test_softened(self):
        for a, b in ('력역', '락낙', '녀여', '림임', '남남', '강강', '류유', '래내', '량양', '니이'):
            self.assertEqual(solve.softened(a), b)

    def test_clean(self):
        self.assertEqual([solve.clean(x) for x in ('쌍용(나사렛대)역', '북구청\n(대구iM뱅크파크)', '서울역(경의선)', '양재(서초구청)')], ['쌍용', '북구청', '서울', '양재'])

    def test_numbers_on_page(self):
        names = list(D['names'])
        first = {solve.ends(n)[0] for n in names}
        dead = [n for n in names if n[-1] not in first]
        soft_dead = [n for n in dead if solve.softened(n[-1]) not in first]
        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        for t in (f'{len(names)}개', f'{len(dead)}개', f'{len(soft_dead)}개', '227', '255'):
            self.assertIn(t, page)


if __name__ == '__main__':
    unittest.main()
