"""Watch a game's work and exit with one line as soon as something is stuck.

    python watch.py <game> [--builds <folder>] [--quiet-log 6] [--no-delivery 75] [--min-free 20] [--now]

Run it in the background for the whole session. When it exits, solve what it says first and start it again.
It warns about a batch Unity of this game whose log stands still, more cards in progress than the limit,
a disk running out, a Captures folder that nobody empties, and too long without a delivery while cards are in progress. It only reads.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

LIMIT, HUSH = 3, 1800          # cards in progress; seconds before the same warning is given again
ROOTS = {}                     # folders beside the projects and in the root of the drive when the watch began
WEIGHED = {}                   # folder: (when, bytes). Weighing takes a while, so only every half hour


def editors(slug):
    """Batch editors of this game: (pid, seconds alive, log). Workers of an editor are not editors."""
    if os.name != 'nt':
        return []
    ask = ("Get-CimInstance Win32_Process -Filter \"Name='Unity.exe'\" | Where-Object { $_.CommandLine -match '-batchmode' "
           "-and $_.CommandLine -notmatch 'AssetImportWorker' } | ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId,"
           "[int]((Get-Date)-$_.CreationDate).TotalSeconds,$_.CommandLine }")
    out = subprocess.run(['powershell', '-NoProfile', '-Command', ask], capture_output=True, text=True, errors='replace').stdout
    found = []
    for line in out.splitlines():
        part = line.split('|', 2)
        if len(part) == 3 and re.search(r'[\\/]%s([-\\/"]|$)' % re.escape(slug), part[2], re.I):
            log = re.search(r'-logFile"?\s+(?:"([^"]+)"|(\S+))', part[2])
            found.append((int(part[0]), int(part[1]), (log.group(1) or log.group(2)) if log else None))
    return found


def weigh(folder):
    if folder not in WEIGHED or time.time() - WEIGHED[folder][0] > 1800:
        size, left = 0, [folder]
        while left:
            try:
                with os.scandir(left.pop()) as items:
                    for i in items:
                        if i.is_dir(follow_symlinks=False):
                            left.append(i.path)
                        elif i.is_file(follow_symlinks=False):
                            size += i.stat(follow_symlinks=False).st_size
            except OSError:
                pass
        WEIGHED[folder] = time.time(), size
    return WEIGHED[folder][1]


def check(game, builds, a):
    now, slug, bad = time.time(), game.name, []
    for pid, alive, log in editors(slug):
        if log and os.path.exists(log) and alive > a.quiet_log * 60:
            still = (now - os.path.getmtime(log)) / 60
            if still > a.quiet_log:
                bad.append((f'unity{pid}', f'Unity {pid} has written nothing for {still:.0f} min ({log})'))
    for place in {game.parent, Path(game.anchor)}:
        have = {p.name for p in place.iterdir() if p.is_dir()}
        for name in sorted(have - ROOTS.setdefault(place, have)):
            bad.append((f'loose{name}', f'new folder outside the projects: {place / name}'))
    free = shutil.disk_usage(game).free / 2 ** 30
    if free < a.min_free:
        bad.append(('disk', f'{free:.0f} GB free on {game.drive or "/"}'))
    captures = game.parent / f'{slug}-data' / 'Captures'
    if captures.is_dir() and weigh(str(captures)) > a.max_captures * 2 ** 30:
        bad.append(('captures', f'{weigh(str(captures)) / 2 ** 30:.0f} GB in Captures: empty what the journal already has'))
    cards = game.parent / f'{slug}-wiki' / 'cards.json'
    if cards.exists():
        data = json.loads(cards.read_text('utf8'))
        doing = [c['id'] for c in (data if isinstance(data, list) else data['cards']) if c.get('state') == 'doing']
        if len(doing) > LIMIT:
            bad.append(('cards', f'{len(doing)} cards in progress, {LIMIT} at most: {doing}'))
        made = [p.stat().st_mtime for p in builds.iterdir() if p.is_dir()] if builds.is_dir() else []
        if doing and made and now - max(made) > a.no_delivery * 60:
            bad.append(('delivery', f'{(now - max(made)) / 60:.0f} min without a delivery'))
    return bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('game', type=Path)
    p.add_argument('--builds', type=Path, help='where deliveries appear, <slug>-data/Builds by default')
    p.add_argument('--quiet-log', type=float, default=6, metavar='MIN')
    p.add_argument('--no-delivery', type=float, default=75, metavar='MIN')
    p.add_argument('--min-free', type=float, default=20, metavar='GB')
    p.add_argument('--max-captures', type=float, default=20, metavar='GB')
    p.add_argument('--hours', type=float, default=12)
    p.add_argument('--now', action='store_true', help='look once and say everything')
    a = p.parse_args()
    game = a.game.resolve()
    if not game.is_dir():
        p.error(f'{game} is not a folder')
    builds = a.builds or game.parent / f'{game.name}-data' / 'Builds'
    if a.now:
        print('\n'.join(m for _, m in check(game, builds, a)) or 'nothing stuck')
        return
    said = Path(tempfile.gettempdir()) / f'unity-project-watch-{game.name}.json'
    end = time.time() + a.hours * 3600
    while time.time() < end:
        try:
            told = {k: t for k, t in json.loads(said.read_text()).items() if time.time() - t < HUSH}
        except (OSError, ValueError):
            told = {}
        new = [(k, m) for k, m in check(game, builds, a) if k not in told]
        if new:
            said.write_text(json.dumps(told | {k: time.time() for k, _ in new}))
            print(time.strftime('%H:%M'), '; '.join(m for _, m in new))
            return
        time.sleep(60)
    print('nothing stuck')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
