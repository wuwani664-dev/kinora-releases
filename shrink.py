# Does the video shrink only when it should? Uses the film and sharers of bench.py.
import re, subprocess, time
def sh(*a): return subprocess.run(['adb', 'shell', *a], capture_output=True, text=True).stdout
def pinned():
    return 'mode=pinned' in sh('dumpsys activity activities') or 'WINDOWING_MODE_PINNED' in sh('dumpsys activity activities')
def check(play):
    print('picture', play()); time.sleep(3)
    sh('cmd', 'statusbar', 'expand-notifications'); time.sleep(3); print('PIP menu pulled down:', pinned()); sh('cmd', 'statusbar', 'collapse'); time.sleep(2)
    # Something opening on top, like the question of a screen recorder.
    sh('am', 'start', '-a', 'android.settings.panel.action.VOLUME'); time.sleep(4); print('PIP question on top:', pinned()); sh('input', 'keyevent', '4'); time.sleep(3)
    sh('input', 'keyevent', '85') if False else None
    sh('input', 'keyevent', '3'); time.sleep(5); print('PIP home screen:', pinned())
    print('playing:', re.findall(r'state=PlaybackState \{state=(\w+)', sh('dumpsys', 'media_session'))[:2], 'audio:', len(re.findall(r'state:started', sh('dumpsys', 'audio'))), flush=True)
