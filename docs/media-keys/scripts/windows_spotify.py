"""One part of the test at a time: python windows_spotify.py A | BE | F | G. WindowsKeys is imported unchanged."""
import ctypes
import json
import os
import random
import subprocess
import sys
import time

from try_windows_keys import WindowsKeys

HERE = os.path.dirname(os.path.abspath(__file__))
BEGAN_AT = os.path.join(HERE, 'began_at.json')
CODES = {'toggle': 0xB3, 'previous': 0xB1, 'next': 0xB0}
JUMP = 2.0  # seconds away from normal play that count as a jump
START = time.perf_counter()
user32 = ctypes.windll.user32
heard = []
results = []


class Stop(Exception):
    pass


def say(text):
    print(f'{time.perf_counter() - START:6.1f}s  {text}', flush=True)


helper = subprocess.Popen(
    ['powershell.exe', '-NoProfile', '-File', os.path.join(HERE, 'windows_media.ps1')],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')


def ask(command):
    helper.stdin.write(command + '\n')
    helper.stdin.flush()
    line = helper.stdout.readline()
    if not line:
        raise Stop('the helper ended')
    answer = json.loads(line)
    if not answer['ok']:
        raise Stop(f'{command}: {answer["error"]}')
    return answer['result']


def spotify():
    """Spotify's session. Stops everything if another app has one, as a key could work that app."""
    sessions = ask('state')['sessions']
    others = [s['app'] for s in sessions if 'spotify' not in s['app'].lower()]
    if others:
        raise Stop(f'another app has a media session: {others}')
    if len(sessions) != 1:
        raise Stop(f'expected one Spotify session, found {len(sessions)}')
    return {**sessions[0], 'at': time.perf_counter()}


def brief(s):
    return f'{s["status"]} "{(s["title"] or "")[:28]}" {s["position"]:.1f}s'


def jump(before, after):
    """How far the position is from where normal play, or a pause, would have it."""
    played = after['at'] - before['at'] if before['status'] == after['status'] == 'Playing' else 0
    return after['position'] - before['position'] - played


def wait_for(test, limit=3.0):
    """The state once the test is true, or the last one at the limit."""
    until = time.perf_counter() + limit
    while True:
        s = spotify()
        if test(s) or time.perf_counter() > until:
            return s
        time.sleep(0.05)


def tap(key):
    user32.keybd_event(CODES[key], 0, 0, 0)
    user32.keybd_event(CODES[key], 0, 2, 0)


def press(check, key, ours, quiet=1.5):
    """One press. Ours: heard once, Spotify untouched. Not ours: unheard, and play/pause obeyed."""
    before = spotify()
    count = len(heard)
    tap(key)
    began = time.perf_counter()
    if ours:
        time.sleep(quiet)
        after = spotify()
        good = after['status'] == before['status'] and after['title'] == before['title'] and abs(jump(before, after)) < JUMP
    else:
        want = 'Paused' if before['status'] == 'Playing' else 'Playing'
        after = wait_for(lambda s: s['status'] == want)
        good = after['status'] == want and after['title'] == before['title']
    took = time.perf_counter() - began
    if not ours:
        time.sleep(0.3)  # a late callback would show here
    got = heard[count:]
    good = good and got == ([key] if ours else [])
    results.append((check, good))
    say(f'{check} {"ok  " if good else "FAIL"} {key:8} | {brief(before)} -> {brief(after)} | jump {jump(before, after):+.1f}s | heard {got} | {took:.2f}s')
    return good


def explore(key):
    """What next or previous does without our keys."""
    before = spotify()
    count = len(heard)
    tap(key)
    after = wait_for(lambda s: s['title'] and (s['title'] != before['title'] or abs(jump(before, s)) > 5), 4)
    time.sleep(0.7)
    after = spotify()
    if after['title'] != before['title']:
        did = 'another episode'
    elif abs(jump(before, after)) > 5:
        did = f'moved {jump(before, after):+.1f}s in the same episode'
    else:
        did = 'nothing'
    say(f'A {key} does: {did} | {brief(before)} -> {brief(after)} | full title now "{after["title"]}" | heard {heard[count:]}')
    return did


def playing():
    """Spotify playing, without a key."""
    if spotify()['status'] != 'Playing':
        ask('play')
        if wait_for(lambda s: s['status'] == 'Playing')['status'] != 'Playing':
            raise Stop('Spotify would not play')


def take(state):
    keys.show(state)
    time.sleep(0.4 + random.random() * 0.2)  # so that G does not always meet the same point of its 200 ms turn
    if keys.error is not None or not keys.thread.is_alive():
        raise Stop(f'the keys were not taken: {keys.error!r}')


def give_back(wait=1.0):
    keys.show('none')
    time.sleep(wait)


def check_a():
    playing()
    first = spotify()
    with open(BEGAN_AT, 'w', encoding='utf-8') as f:
        json.dump({'title': first['title'], 'position': first['position'], 'end': first['end']}, f)
    say(f'began at: "{first["title"]}" {first["position"]}s of {first["end"]}s')
    if not (press('A', 'toggle', False) and press('A', 'toggle', False)):
        raise Stop('play/pause failed without our keys, so the rest means nothing')
    explore('next')
    explore('previous')


def checks_b_to_e():
    for check, state in (('B', 'playing'), ('C', 'paused')):
        playing()
        take(state)
        for key in CODES:
            press(check, key, True)
    give_back()
    press('D', 'toggle', False)
    press('D', 'toggle', False)
    ask('pause')
    if wait_for(lambda s: s['status'] == 'Paused')['status'] != 'Paused':
        raise Stop('Spotify would not pause for E')
    take('playing')
    playing()
    say('E: Spotify was started by TryPlayAsync while the keys were ours')
    for key in CODES:
        press('E', key, True)
    give_back()
    press('E', 'toggle', False)
    press('E', 'toggle', False)


def check_f():
    for _ in range(10):
        playing()
        take('playing')
        press('F', 'toggle', True, quiet=0.8)
        give_back()
        press('F', 'toggle', False)
        press('F', 'toggle', False)


def check_g():
    for _ in range(6):
        take('playing')
        thread = keys.thread
        began = time.perf_counter()
        keys.show('none')
        thread.join(2)
        say(f'G keys let go {(time.perf_counter() - began) * 1000:.0f} ms after none')
    for delay in (0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3) * 2:
        playing()
        take('playing')
        count = len(heard)
        thread = keys.thread
        keys.show('none')
        if delay:
            time.sleep(delay)
        tap('toggle')
        began = time.perf_counter()
        reached = wait_for(lambda s: s['status'] == 'Paused', 1.5)['status'] == 'Paused'
        took = time.perf_counter() - began
        thread.join(1)
        got = heard[count:]
        who = {(True, False): 'ours', (False, True): 'Spotify', (True, True): 'BOTH', (False, False): 'LOST'}[bool(got), reached]
        results.append(('G', who in ('ours', 'Spotify')))
        say(f'G press {delay * 1000:3.0f} ms after none -> {who} | heard {got}{f" | paused after {took:.2f}s" if reached else ""}')


keys = WindowsKeys(heard.append)
code = 0
try:
    say(f'start: {brief(spotify())}')
    {'A': check_a, 'BE': checks_b_to_e, 'F': check_f, 'G': check_g}[sys.argv[1]]()
except Stop as stop:
    say(f'STOPPED: {stop}')
    code = 1
finally:
    try:
        keys.show('none')
    except Exception as err:
        say(f'key error: {err!r}')
    if keys.thread is not None:
        keys.thread.join(3)
    try:
        if spotify()['status'] == 'Playing':
            ask('pause')
        say(f'end: {brief(wait_for(lambda s: s["status"] == "Paused"))}')
    except Stop as stop:
        say(f'could not leave Spotify paused: {stop}')
    helper.stdin.close()
for check in sorted({c for c, _ in results}):
    marks = [good for c, good in results if c == check]
    print(f'{check}: {sum(marks)} of {len(marks)} presses as expected')
sys.exit(code or (0 if all(good for _, good in results) else 1))
