# events.py
from queue import Queue, Empty

_q = Queue()
_state = {
    "calibrated": False,
    "last_event": None
}

def push_event(event: str):
    """Push event like 'CALIB_DONE','SELECT','RESET'."""
    if event == "CALIB_DONE":
        _state["calibrated"] = True
    _state["last_event"] = event
    _q.put(event)

def get_event():
    try:
        return _q.get_nowait()
    except Empty:
        return None

def is_calibrated():
    return _state["calibrated"]

def get_last_event():
    return _state["last_event"]