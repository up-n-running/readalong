"""Logs every change in Spotify's state: python windows_spotify_trace.py watch:8 tap:next watch:5 ask:pause ..."""
import ctypes
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CODES = {'toggle': 0xB3, 'previous': 0xB1, 'next': 0xB0}
user32 = ctypes.windll.user32
helper = subprocess.Popen(
    ['powershell.exe', '-NoProfile', '-File', os.path.join(HERE, 'windows_media.ps1')],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')
last = None


def ask(command):
    helper.stdin.write(command + '\n')
    helper.stdin.flush()
    answer = json.loads(helper.stdout.readline())
    if not answer['ok']:
        sys.exit(f'{command}: {answer["error"]}')
    return answer['result']


def say(text):
    now = time.time()
    print(f'{time.strftime("%H:%M:%S", time.localtime(now))}.{int(now % 1 * 10)}  {text}', flush=True)


def look():
    global last
    sessions = ask('state')['sessions']
    if [s['app'] for s in sessions] != ['Spotify.exe']:
        sys.exit(f'STOPPED: media sessions are {[s["app"] for s in sessions]}')
    s = {**sessions[0], 'at': time.perf_counter()}
    if last is None:
        why = 'first'
    else:
        played = s['at'] - last['at'] if s['status'] == last['status'] == 'Playing' else 0
        off = s['position'] - last['position'] - played
        why = ' '.join(filter(None, [
            'STATUS' if s['status'] != last['status'] else '',
            'TITLE' if s['title'] != last['title'] else '',
            f'JUMP {off:+.1f}s' if abs(off) > 1.5 else '']))
    if why:
        say(f'   {why}: {s["status"]} "{s["title"]}" {s["position"]:.1f}/{s["end"]:.0f}s')
    last = s


look()
for step in sys.argv[1:]:
    what, _, value = step.partition(':')
    if what == 'watch':
        until = time.perf_counter() + float(value)
        while time.perf_counter() < until:
            look()
            time.sleep(0.05)
        say(f'   after {value}s: {last["status"]} "{last["title"][:30]}" {last["position"]:.1f}s')
    elif what == 'tap':
        look()
        say(f'TAP {value}')
        user32.keybd_event(CODES[value], 0, 0, 0)
        user32.keybd_event(CODES[value], 0, 2, 0)
    else:
        say(f'ASK {value} -> {ask(value)}')
helper.stdin.close()
