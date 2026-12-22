#!/usr/bin/env python3
"""tests/layout.py — which screen is which, and what is applied how. No screen,
no GNOME session: Mutter's state is made up here, and what would be applied is
recorded. Writes only below a temporary folder. Needs python3 with PyGObject.

    python3 tests/layout.py
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = tmp.name
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "lib"))
import gnomemonitor as gm  # noqa: E402

loader = importlib.machinery.SourceFileLoader("cli", os.path.join(ROOT, "bin", "gnome-monitor"))
cli = importlib.util.module_from_spec(importlib.util.spec_from_loader("cli", loader))
loader.exec_module(cli)

bad = 0


def check(name, cond, got=""):
    global bad
    print(("ok   " if cond else "BUG  ") + name + ("" if cond else f"   [{got}]"))
    bad += not cond


def mon(conn, product="Twin", serial="", vendor="ACME", modes=("1920x1080@60.000", "1920x1080@144.000")):
    ms = [gm.Mode(i, *map(int, i.split("@")[0].split("x")), float(i.split("@")[1]), False, 1.0, [1.0],
                  is_current=k == 0, is_preferred=k == 0) for k, i in enumerate(modes)]
    m = gm.Monitor(conn, vendor, product, serial, product, False, ms)
    m.mode = ms[0]
    return m


def state(*mons, on=None):
    on = mons if on is None else on
    return gm.State(1, list(mons), [gm.Logical(1920 * i, 0, 1.0, 0, i == 0, [m]) for i, m in enumerate(on)],
                    gm.LOGICAL, False)


def profile(*mons):
    return gm.Layout(state(*mons)).to_profile()


def where(lay):
    """connector -> x"""
    return {m.connector: l.x for l in lay.logicals for m in l.monitors}


# ── which screen is which ────────────────────────────────────────────────────
p = profile(mon("DP-1", "Left", "1"), mon("DP-2", "Right", "2"))
lay, _ = gm.layout_from_profile(p, state(mon("DP-2", "Left", "1"), mon("DP-1", "Right", "2")))
check("other ports: the serial number decides", where(lay) == {"DP-2": 0, "DP-1": 1920} and not lay.doubts, where(lay))

p = profile(mon("DP-1", serial="1"), mon("DP-2", serial="2"))
lay, _ = gm.layout_from_profile(p, state(mon("DP-3", serial="2"), mon("DP-4", serial="9")))
check("a screen that only resembles an entry does not take the place of the right one",
      where(lay) == {"DP-4": 0, "DP-3": 1920}, where(lay))
check("and the one that took a place is a doubt", len(lay.doubts) == 1, lay.doubts)

lay, _ = gm.layout_from_profile(profile(mon("DP-1", serial="1")), state(mon("DP-2", serial="8"), mon("DP-3", serial="9")))
check("another serial, another port, two alike: a doubt, whatever their order", len(lay.doubts) == 1, lay.doubts)

twins = profile(mon("DP-1"), mon("DP-2"))
lay, _ = gm.layout_from_profile(twins, state(mon("DP-2"), mon("DP-1")))
check("twins without a serial, same ports: certain", where(lay) == {"DP-1": 0, "DP-2": 1920} and not lay.doubts, lay.doubts)
lay, _ = gm.layout_from_profile(twins, state(mon("DP-1"), mon("DP-3")))
check("twins without a serial, one on another port: a doubt", len(lay.doubts) == 1, lay.doubts)

lay, notes = gm.layout_from_profile(profile(mon("DP-1", "Solo", "1")), state(mon("HDMI-1", "Solo", "7")))
check("the only one of its model, with another serial: taken, and said", where(lay) == {"HDMI-1": 0}
      and not lay.doubts and "another serial" in " ".join(notes), notes)

lay, notes = gm.layout_from_profile(profile(mon("DP-1", "A", "1"), mon("DP-2", "B", "2")), state(mon("DP-1", "A", "1")))
check("a screen that is not connected is named", lay.missing == ["B"] and not lay.doubts, lay.missing)

lay, _ = gm.layout_from_profile(profile(mon("DP-1", "A", "1", modes=("3840x2160@60.000",))), state(mon("DP-1", "A", "1")))
check("a saved mode that is gone is a doubt", len(lay.doubts) == 1, lay.doubts)

# ── quietly, or with GNOME's question ────────────────────────────────────────
applied = []
now = [None]
gm.get_state = lambda: now[0]
real_apply = gm.Layout.apply


def fake_apply(self, method=None):
    method = self.method(method)
    applied.append((method, where(self)))
    if method == gm.TEMPORARY:
        gm.save_last_applied(self)


gm.Layout.apply = fake_apply


def run(*argv):
    applied.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        rc = cli.main(list(argv))
    return rc, out.getvalue()


now[0] = state(mon("DP-1", "A", "1"), mon("DP-2", "B", "2"))
run("save", "desk")
now[0] = state(mon("DP-1", "A", "1"), mon("DP-2", "B", "2"), on=[])
now[0].logicals = [gm.Logical(0, 0, 1.0, 0, True, [now[0].monitors[1]])]
run("apply", "desk")
check("a saved layout on its own screens: quietly", applied == [(gm.TEMPORARY, {"DP-1": 0, "DP-2": 1920})], applied)

now[0] = state(mon("DP-1"), mon("DP-2"))
run("save", "twins")
now[0] = state(mon("DP-1"), mon("DP-3"))
before = open(gm.LAST_APPLIED_FILE).read()
rc, out = run("apply", "twins")
check("a guess: GNOME asks to keep it", [a[0] for a in applied] == [gm.PERSISTENT] and "GNOME asks" in out, (applied, out))
check("and it is not what the next login puts back", open(gm.LAST_APPLIED_FILE).read() == before)
run("apply", "twins", "--temporary")
check("--temporary is quiet all the same", [a[0] for a in applied] == [gm.TEMPORARY], applied)

now[0] = state(mon("DP-1", "A", "1"))
run("mode", "DP-1", "1920x1080@144")
check("a mode the screen never ran at: GNOME asks", [a[0] for a in applied] == [gm.PERSISTENT], applied)
now[0].monitors[0].modes[0].is_current, now[0].monitors[0].modes[1].is_current = False, True
now[0].monitors[0].mode = now[0].monitors[0].modes[1]
run("show")
now[0] = state(mon("DP-1", "A", "1"))
run("mode", "DP-1", "1920x1080@144")
check("one it has run at: quietly", [a[0] for a in applied] == [gm.TEMPORARY], applied)

# ── at login ─────────────────────────────────────────────────────────────────
now[0] = state(mon("DP-1"), mon("DP-2"))
gm.save_last_applied(gm.Layout(now[0]))
now[0] = state(mon("DP-3"), mon("DP-4"))
rc, out = run("restore", "--wait", "0")
check("login: which screen is which is not guessed", applied == [] and "not certain" in out, (applied, out))

a, b = mon("DP-1", "A", "1"), mon("DP-2", "B", "2")
gm.save_last_applied(gm.Layout(state(b, a)))
late = [state(a), state(a), state(a, b)]
gm.get_state = lambda: late.pop(0) if len(late) > 1 else late[0]
cli.time.sleep = lambda s: None
run("restore", "--wait", "5")
check("login: a screen that turns up late is waited for", applied and applied[-1][1] == {"DP-2": 0, "DP-1": 1920}, applied)

# ── files ────────────────────────────────────────────────────────────────────
gm.get_state = lambda: now[0]
now[0] = state(a, b)
before = open(gm.profile_path("desk")).read()
real = gm.os.fsync


def full(_fd):
    raise OSError(28, "No space left on device")


gm.os.fsync = full
try:
    gm.save_profile("desk", gm.Layout(now[0]))
    failed = False
except OSError:
    failed = True
gm.os.fsync = real
check("a full disk while saving: the old profile stays", failed and open(gm.profile_path("desk")).read() == before
      and json.loads(before) and not [f for f in os.listdir(gm.PROFILES_DIR) if f.endswith(".tmp")])

print()
if bad:
    print(f"{bad} check(s) failed")
    sys.exit(1)
print("all checks passed")
