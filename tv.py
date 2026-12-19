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
for s in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'): sh('shell', 'settings', 'put', 'global', s, '0')
print(sh('install', '-r', sys.argv[1]))
print(sh('shell', 'wm', 'size'), sh('shell', 'wm', 'density'))
sh('shell', 'monkey', '-p', 'com.kinora.app', '-c', 'android.intent.category.LEANBACK_LAUNCHER', '1'); time.sleep(12)
shot('a-welcome')
for _ in range(14):
    f = key(DOWN)
    if f and 'without an account' in f[0]: break
key(OK, 4)
print('now:', [t for _, t, *_ in nodes()][:3]); shot('b-after')
# the profile chooser, when there is one
if any("Who's watching" in t for _, t, *_ in nodes()): key(DOWN); key(OK, 4)
time.sleep(15); shot('c-home'); print('HOME focus', focus())
for k in (DOWN, DOWN, DOWN, DOWN, DOWN): key(k)
shot('d-row')
key(OK, 10); shot('e-title'); print('TITLE focus', focus())
for k in (DOWN, DOWN, DOWN, UP, UP, UP): key(k)
key(BACK, 3); print('back on home', focus())
key(DOWN); key(DOWN)
key(BACK, 2); shot('f-back')
for k in (RIGHT,) * 5: key(k)
key(OK, 3); shot('g-settings')
for k in (DOWN, DOWN, OK): key(k, 1.5)
shot('h-page')
for k in (BACK, BACK, BACK): key(k, 1.5)
print(sh('shell', 'dumpsys activity activities | grep -m1 ResumedActivity'))
print(sh('logcat', '-d', '-s', 'AndroidRuntime:E')[-3000:])
