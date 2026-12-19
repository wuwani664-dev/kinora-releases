# Measures how long the app needs from the tap to the first picture, with simulated sharers on this machine.
import subprocess, time, re, json, base64, sys, os, threading, http.server, socket, struct, urllib.parse
import libtorrent as lt
PEERS, RATE, DELAY = 10, int(os.environ.get('RATE', 250)), 30   # sharers, KB/s of each, ms one way
def run(c, **k): return subprocess.run(c, shell=True, capture_output=True, text=True, **k)
def sh(*a, t=60): return subprocess.run(['adb', 'shell', *a], capture_output=True, text=True, timeout=t).stdout
def films():
    if os.path.exists('/tmp/films/end.mp4'): return
    os.makedirs('/tmp/films', exist_ok=True)
    print(run('ffmpeg -y -loglevel error -f lavfi -i testsrc2=s=1280x720:r=24 -f lavfi -i sine=f=300:r=48000 -t 180 -c:v libx264 -preset ultrafast -x264-params bframes=2:keyint=240 -b:v 2000k -maxrate 2000k -bufsize 4000k -c:a aac -b:a 192k -ac 2 /tmp/films/a.mkv').stderr[-500:])
    for n, o in (('end.mp4', ''), ('front.mp4', '-movflags +faststart'), ('film.mkv', '')):
        print(n, run(f'ffmpeg -y -loglevel error -stream_loop 50 -i /tmp/films/a.mkv -c copy {o} /tmp/films/{n}').stderr[-300:], os.path.getsize('/tmp/films/' + n) >> 20, 'MB', flush=True)
def torrent(n):
    fs = lt.file_storage(); lt.add_files(fs, '/tmp/films/' + n)
    t = lt.create_torrent(fs, 4 * 1024 * 1024, flags=lt.create_torrent.v1_only); lt.set_piece_hashes(t, '/tmp/films')
    b = lt.bencode(t.generate()); open(f'/tmp/films/{n}.torrent', 'wb').write(b); return lt.torrent_info(lt.bdecode(b))
def seed(names):
    ss = []
    for i in range(PEERS):
        s = lt.session({'listen_interfaces': f'198.18.0.{10+i}:6881', 'enable_dht': False, 'enable_lsd': False, 'enable_upnp': False, 'enable_natpmp': False,
            'upload_rate_limit': RATE * 1024, 'allow_multiple_connections_per_ip': True, 'alert_mask': 0, 'seed_choking_algorithm': 0, 'unchoke_slots_limit': 20})
        for n in names:
            p = lt.add_torrent_params(); p.ti = lt.torrent_info(f'/tmp/films/{n}.torrent'); p.save_path = '/tmp/films'; p.flags |= lt.torrent_flags.seed_mode; s.add_torrent(p)
        ss.append(s)
    print('seeding', flush=True); time.sleep(100000)
class T(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = b''.join(socket.inet_aton(f'198.18.0.{10+i}') + struct.pack('>H', 6881) for i in range(PEERS))
        b = b'd8:intervali60e5:peers%d:%se' % (len(b), b); self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
NAMES = ['end.mp4', 'front.mp4', 'film.mkv']
if sys.argv[1] == 'seed': seed(NAMES)
films(); hashes = {n: str(torrent(n).info_hashes().v1) for n in NAMES}
print(run(f'''sudo ip netns add sw; sudo ip link add v0 type veth peer name v1; sudo ip link set v1 netns sw; sudo ip addr add 198.18.0.1/24 dev v0; sudo ip link set v0 up
for i in $(seq {PEERS}); do sudo ip netns exec sw ip addr add 198.18.0.$((9+i))/24 dev v1; done; sudo ip netns exec sw ip link set v1 up; sudo ip netns exec sw ip link set lo up
sudo tc qdisc add dev v0 root netem delay {DELAY}ms limit 20000; sudo ip netns exec sw tc qdisc add dev v1 root netem delay {DELAY}ms limit 20000''').stderr)
sd = subprocess.Popen(['sudo', 'ip', 'netns', 'exec', 'sw', sys.executable, __file__, 'seed'])
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', 6969), T).serve_forever, daemon=True).start(); time.sleep(4)
for apk in sys.argv[1:]:
    print('=====', apk, subprocess.run(['adb', 'install', '-r', apk], capture_output=True, text=True).stdout.strip(), flush=True)
    for n in NAMES:
        for r, looks in enumerate((0, 0, 3000, 8000)):
            sh('am', 'force-stop', 'com.kinora.app'); sh('pm', 'clear', 'com.kinora.app'); sh('rm', '-rf', '/sdcard/Android/data/com.kinora.app/files'); time.sleep(3); subprocess.run(['adb', 'logcat', '-c']); time.sleep(1)
            j = json.dumps({'streams': [{'name': 'T', 'infoHash': hashes[n], 'fileIdx': 0, 'sources': ['tracker:http://10.0.2.2:6969/announce']}]})
            sh('am', 'start', '-n', 'com.kinora.app/.MainActivity', '--es', 'looks', str(looks), '--es', 'streams', base64.b64encode(j.encode()).decode())
            end = time.time() + 75; log = ''
            while time.time() < end and 'first picture' not in log:
                time.sleep(1); log = subprocess.run(['adb', 'logcat', '-d', '-v', 'epoch', '-s', 'KinoraTorrent:I', 'AndroidRuntime:E'], capture_output=True, text=True).stdout
            time.sleep(1); rows = [(float(m[1]), m[2]) for m in re.finditer(r'^\s*(\d+\.\d+).*?(?:KinoraTorrent|AndroidRuntime): (.*)$', log, re.M)]
            t0 = next((t for t, x in rows if x == 'TAP'), rows[0][0] if rows else 0)
            res = next((t - t0 for t, x in rows if x == 'first picture'), None)
            print(f'RESULT {os.path.basename(apk)} {n} looks={looks} {"-" if res is None else round(res, 2)} s', flush=True)
            if r in (0, 3) or res is None:
                for t, x in rows[:30]: print(f'    {t - t0:6.2f}  {x[:170]}')
            sh('am', 'force-stop', 'com.kinora.app')
sd.terminate()
