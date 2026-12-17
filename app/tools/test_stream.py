"""Self-check for flow control and coordinate mapping. Run: python tools/test_stream.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.screen_capturer import ClientStream, screen_capturer
from server import DeskTabServer

s = ClientStream(35, 60, 1.0)
assert s.window == 2
s.sent_at = {1: 0.0, 2: 0.0}
assert not s.can_send()
s.ack(1, now=0.01)
assert s.can_send() and s.adapt == 1.0
s.ack(1, now=0.01)  # duplicate and unknown ids are ignored
s.ack("x", now=0.01)

# A congested link lowers quality and resolution, a recovered one restores them.
t = 1.0
for i in range(10):
    s.sent_at = {i: t}
    t += 0.5
    s.ack(i, now=t)
assert s.adapt == 0.4 and s.low_res
for i in range(40):
    s.sent_at = {i: t}
    s.ack(i, now=t + 0.01)
    t += 0.3
assert s.adapt == 1.0 and not s.low_res

# A long but steady round trip needs more frames in flight, not less quality.
s = ClientStream(35, 60, 1.0)
t = 0.0
for i in range(20):
    s.sent_at = {i: t}
    t += 0.3
    s.ack(i, now=t - 0.15)
assert s.window in (10, 11) and s.adapt == 1.0

mon = screen_capturer.get_active_monitor_bounds()
assert DeskTabServer._point({"x": 0, "y": 0}) == (mon["left"], mon["top"])
assert DeskTabServer._point({"x": 9, "y": 1}) == (mon["left"] + mon["width"] - 1, mon["top"] + mon["height"] - 1)
assert DeskTabServer._point({}) == (None, None)
print("OK")
