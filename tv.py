# Drives Kinora with remote keys on an emulated TV and says what is selected after each key.
import subprocess, time, re, base64, sys
def sh(*a, raw=False):
    r = subprocess.run(['adb', *a], capture_output=True, timeout=90); return r.stdout if raw else r.stdout.decode('utf8', 'replace')
def nodes():
    for _ in range(6):
        o = sh('shell', 'uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml; rm -f /sdcard/u.xml')
        if '<node' in o: break
        time.sleep(1)
    out = []
    import xml.etree.ElementTree as E
    try: root = E.fromstring(o[o.index('<?xml'):])
    except Exception as e: return []
    def walk(n, inside):
        f = n.get('focused') == 'true'
        t = [x.get('text') or x.get('content-desc') for x in n.iter() if (x.get('text') or x.get('content-desc'))]
        out.append((f, ' | '.join(t)[:90], n.get('bounds'), n.get('class'), n))
        for c in n: walk(c, inside)
    walk(root, False); return out
def focus():
    f = [(t, b, c) for f, t, b, c, _ in nodes() if f]
    return f[-1] if f else None
def key(k, wait=0.9):
    sh('shell', 'input', 'keyevent', k); time.sleep(wait); f = focus(); print(f'KEY {k:6} -> {f}', flush=True); return f
def shot(name):
    open('/tmp/s.png', 'wb').write(sh('exec-out', 'screencap', '-p', raw=True))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', '/tmp/s.png', '-vf', 'scale=800:-1', '-q:v', '7', '/tmp/s.jpg'])
    print('PIC', name + '.jpg', base64.b64encode(open('/tmp/s.jpg', 'rb').read()).decode(), flush=True)
def tap_text(t):
    for f, tx, b, c, n in reversed(nodes()):
        if (n.get('text') or '') == t:
            x1, y1, x2, y2 = map(int, re.findall(r'\d+', b)); sh('shell', 'input', 'tap', str((x1+x2)//2), str((y1+y2)//2)); return True
    return False
UP, DOWN, LEFT, RIGHT, OK, BACK = '19', '20', '21', '22', '23', '4'
steps = []
def snap(name, wait=1.2):
    time.sleep(wait)
    n = len(steps); open('/tmp/s.png', 'wb').write(sh('exec-out', 'screencap', '-p', raw=True))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', '/tmp/s.png', '-vf', 'scale=640:-1', f'/tmp/f{n:02}.png'])
    steps.append(name); print('STEP', n, name, flush=True)
def press(k, name, wait=1.2): sh('shell', 'input', 'keyevent', k); snap(name, wait)
def sheets(tag):
    for a in range(0, len(steps), 8):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-start_number', str(a), '-i', '/tmp/f%02d.png', '-frames:v', '1', '-vf', 'tile=2x4:padding=6', '-q:v', '6', '/tmp/s.jpg'])
        print('PIC', f'{tag}{a // 8}.jpg', base64.b64encode(open('/tmp/s.jpg', 'rb').read()).decode(), flush=True)
def start(): sh('shell', 'monkey', '-p', 'com.kinora.app', '-c', 'android.intent.category.LEANBACK_LAUNCHER', '1')
for s in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'): sh('shell', 'settings', 'put', 'global', s, '1')
print(sh('install', '-r', sys.argv[1]))
start(); snap('welcome', 14)
for _ in range(5):
    if tap_text('Continue without an account'): break
    print([t for _, t, *_ in nodes()][:4]); time.sleep(2)
snap('after welcome', 5)
if any("Who's watching" in t for _, t, *_ in nodes()): press(DOWN, 'chooser down'); press(OK, 'chooser ok', 5)
time.sleep(15)
# From here only the remote: start again without a finger on the screen.
sh('shell', 'am', 'force-stop', 'com.kinora.app'); sh('shell', 'input', 'keyevent', '3'); time.sleep(2); sh('shell', 'input', 'keyevent', DOWN); time.sleep(1); start()
snap('home loaded', 25)
press(DOWN, 'down 1'); press(DOWN, 'down 2')
press(RIGHT, 'right'); press(OK, 'title opens', 9)
press(DOWN, 'title down'); press(DOWN, 'title down 2'); press(UP, 'title up'); press(UP, 'title up 2')
sh('shell', 'input', 'keyevent', OK); time.sleep(6)
print('STREAMS OPEN', any(t in ('Seeders', 'Any quality', 'Smooth', 'All') for t in [n.get('text') for *_, n in nodes()]), flush=True)
press(BACK, 'back to title', 3); press(BACK, 'back to home', 3); press(LEFT, 'left')
press(BACK, 'home back', 2)
for i in range(5): press(RIGHT, f'right {i+1}', 0.8)
press(OK, 'ok', 2); press(DOWN, 'down'); press(DOWN, 'down'); press(OK, 'ok', 2); press(BACK, 'back', 2); press(BACK, 'back', 2); press(BACK, 'back', 2)
press(DOWN, 'down from tabs'); press(UP, 'up to tabs')
sheets('p'); steps.clear()
for s in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'): sh('shell', 'settings', 'put', 'global', s, '0')
sh('shell', 'am', 'force-stop', 'com.kinora.app'); start(); snap('no animations', 12)
press(DOWN, 'chooser'); press(OK, 'ok', 10); press(DOWN, 'down'); sheets('still')
print(sh('logcat', '-d', '-s', 'AndroidRuntime:E')[-3000:])
