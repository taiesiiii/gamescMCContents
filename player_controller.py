import time
import pydirectinput
from sympy import false, true
from pushKey import push
from upKey import upKey
from downKey import downKey
pydirectinput.PAUSE = 0

class PlayerController:
    def __init__(self):
        self.FLG_FORWARD = false
        self.px_per_deg = 5
        self._last_time = time.perf_counter()

    def _get_dt(self) -> float:
        now = time.perf_counter()
        dt = now - self._last_time
        self._last_time = now
        return dt
    
    def forward_start(self):
        if self.FLG_FORWARD==false:
            self.FLG_FORWARD = true
            downKey('w')

    def forward_stop(self):
        if self.FLG_FORWARD==true:
            self.FLG_FORWARD = false
            upKey('w')

    def turn_right(self, gz):
        self.FLG_TURN_RIGHT = True
        self.FLG_TURN_LEFT = False
        dx = int(abs(gz) * self._get_dt() * self.px_per_deg)
        if dx > 0:
            pydirectinput.moveRel(dx, 0, relative=True)