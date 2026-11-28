# F9: import každého modulu ze sys.stdlib_module_names (bez GUI/OS-specifických) — web vs desktop 5.3.0. 'OPS pystd <mod> ok|ERR <typ>'.
import sys, os
def out(*a): print(*a); sys.stdout.flush()
SKIP = {'antigravity', 'this', 'idlelib', 'tkinter', 'turtle', 'turtledemo', '_tkinter', 'msvcrt', 'winreg', 'winsound', '_winapi', 'nt', '_wmi',
        '_overlapped', 'posix', 'pwd', 'grp', 'termios', 'tty', 'pty', 'fcntl', 'resource', 'syslog', 'curses', '_curses', '_curses_panel', 'readline',
        'nis', 'spwd', 'crypt', 'ossaudiodev', '_posixsubprocess', '_posixshmem', 'mmap', 'select', '_scproxy', '_osx_support', 'multiprocessing',
        '_multiprocessing', 'sqlite3', 'ensurepip', 'lib2to3', 'venv', 'pydoc', 'pydoc_data', '_android_support', '_ios_support', '_apple_support',
        'msilib', '_msi', 'webbrowser', '_pyrepl', 'test', 'unittest', 'doctest', 'pdb', 'xxsubtype', 'xxlimited', 'xxlimited_35', '_testcapi',
        '_testinternalcapi', '_testbuffer', '_testimportmultiple', '_testmultiphase', '_testsinglephase', '_xxtestfuzz', '_ctypes_test', '_testclinic', '_testlimitedcapi', '_testexternalinspection'}
def run():
    for m in sorted(sys.stdlib_module_names):
        if m in SKIP or m.startswith('__'): continue
        try: __import__(m); out('OPS pystd', m, 'ok')
        except BaseException as e: out('OPS pystd', m, 'ERR', type(e).__name__)
    try:
        import sqlite3, bz2
        c = sqlite3.connect(':memory:'); c.execute('create table t(a, b)'); c.executemany('insert into t values (?, ?)', [(i, str(i) * 3) for i in range(100)])
        r = c.execute('select count(*), sum(a), max(b) from t').fetchone(); out('OPS pyfun sqlite3', r, sqlite3.sqlite_version_info[0])
        d = bz2.compress(b'blender' * 1000); out('OPS pyfun bz2', len(d) < 200, bz2.decompress(d) == b'blender' * 1000)
    except BaseException as e: out('OPS pyfun ERR', type(e).__name__, str(e)[:80])
    out('OPS_DONE')
if os.environ.get('DESK') == '1': run()
else:
    import bpy; bpy.app.timers.register(lambda: run(), first_interval=1.0)
