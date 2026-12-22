"""Drop privileges and supervise GuoTrace HTTPS server + ingress proxy."""
import os
import signal
import subprocess
import sys
import time

os.chdir('/app')
os.setgroups([])
os.setgid(12001)
os.setuid(12001)

procs = [
    subprocess.Popen([sys.executable, 'server.py']),
    subprocess.Popen([sys.executable, 'ingress_proxy.py']),
]


def stop_all():
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    deadline = time.monotonic() + 15
    for proc in procs:
        while proc.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
        if proc.poll() is None:
            proc.kill()


def on_signal(signum, frame):
    stop_all()
    raise SystemExit(0)


signal.signal(signal.SIGTERM, on_signal)
signal.signal(signal.SIGINT, on_signal)

while True:
    time.sleep(0.5)
    for proc in procs:
        code = proc.poll()
        if code is not None:
            stop_all()
            sys.exit(code if code else 1)
