"""Shared helpers for the kit's tests (standard library only).

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import os
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# SKILL.md's byte cap, one for every size test: the 0.22.0 SKILL.md (15,569 bytes) plus about 1%.
SKILL_CAP = 15700  # 0.28.0: 15,695 with lean rule 10; 0.25.0: + 69 bytes, lean rule 8 (400k/240k/320k)
FAKE_HOME = tempfile.mkdtemp(prefix='kit-home-')


def path(*parts):
    return os.path.join(KIT, *parts)


def run(script, *args, env=None, cwd=None, timeout=600):
    """Run a kit script (Python or Node) and return the CompletedProcess (text, captured)."""
    e = dict(os.environ)
    e.setdefault('PYTHONPYCACHEPREFIX', os.path.join(os.path.expanduser('~'), '.cache', 'kit-pyc'))
    # Never the developer's real profile: an empty fake home and no KITWP_PROFILE unless the test sets them.
    e.update({'HOME': FAKE_HOME, 'USERPROFILE': FAKE_HOME, 'KITWP_PROFILE': ''})
    if env:
        e.update(env)
    full = path(script)
    cmd = ([sys.executable, full] if script.endswith('.py') else ['node', full]) + [str(a) for a in args]
    # The scripts write UTF-8 (even to a Windows pipe), so read it as UTF-8.
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=e, cwd=cwd,
                          timeout=timeout)


def load(script, name=None):
    """Import a kit script as a module (file names may contain dashes). The script must guard its main code."""
    full = path(script)
    spec = importlib.util.spec_from_file_location(name or os.path.basename(script).replace('-', '_')[:-3], full)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
