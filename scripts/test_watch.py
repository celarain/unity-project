"""Checks of watch.py with a made-up game: python test_watch.py"""
import json, os, sys, tempfile, time, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import watch


def main():
    with tempfile.TemporaryDirectory() as t:
        game = Path(t) / 'park'
        builds = Path(t) / 'park-data' / 'Builds'
        for p in (game, builds / '0001', Path(t) / 'park-wiki'):
            p.mkdir(parents=True)
        cards = Path(t) / 'park-wiki' / 'cards.json'
        log = Path(t) / 'unity.log'
        log.write_text('')
        a = types.SimpleNamespace(quiet_log=6, no_delivery=75, min_free=0, max_captures=1)
        doing = lambda n: cards.write_text(json.dumps([{'id': i, 'state': 'doing'} for i in range(n)]))
        said = lambda: [k for k, _ in watch.check(game, builds, a)]
        watch.editors = lambda slug: [(7, 3600, str(log))]
        doing(3)
        assert said() == [], said()
        doing(4)
        assert said() == ['cards'], said()
        doing(1)
        old = time.time() - 3 * 3600
        os.utime(log, (old, old))
        assert said() == ['unity7'], said()
        os.utime(builds / '0001', (old, old))
        assert said() == ['unity7', 'delivery'], said()
        doing(0)                                    # nothing in progress: nobody waits for a delivery
        assert said() == ['unity7'], said()
        a.min_free = 10 ** 9
        assert said() == ['unity7', 'disk'], said()
        a.min_free, a.max_captures = 0, .5 / 2 ** 30
        (Path(t) / 'park-data' / 'Captures').mkdir()
        assert said() == ['unity7'], said()
        (Path(t) / 'park-data' / 'Captures' / 'a.png').write_bytes(b'1234')
        assert said() == ['unity7'], said()         # weighed a moment ago
        watch.WEIGHED.clear()
        assert said() == ['unity7', 'captures'], said()
        (Path(t) / 'arte-tmp').mkdir()
        assert said() == ['unity7', 'loosearte-tmp', 'captures'], said()
    print('watch: 10 checks passed')


if __name__ == '__main__':
    main()
