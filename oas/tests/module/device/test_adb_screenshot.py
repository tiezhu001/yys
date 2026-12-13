import cv2
import numpy as np

from module.device.method.adb import Adb

SCREENCAP_WARNING = (
    b'[Warning] Multiple displays were found, but no display id was specified! '
    b'Defaulting to the first display found, however this default is not guaranteed '
    b'to be consistent across captures. A display id should be specified.\n'
    b'A display ID can be specified with the [-d display-id] option.\n'
    b'See "dumpsys SurfaceFlinger --display-id" for valid display IDs.\n\n'
)


def test_load_screenshot_with_screencap_warning():
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode('.png', image)
    assert ok

    result = Adb._Adb__load_screenshot(SCREENCAP_WARNING + encoded.tobytes(), method=0)

    assert result.shape == (720, 1280, 3)


WINDOW_DISPLAYS = """
Display: mDisplayId=0 (organized)
  mCurrentFocus=Window{1 u0 app.lawnchair/.LawnchairLauncher}
Display: mDisplayId=2 (organized)
  mCurrentFocus=Window{2 u0 com.netease.onmyoji.wyzymnqsd_cps/com.netease.onmyoji.Client}
"""

DUMPSYS_DISPLAY = """
  Logical Displays: size=2
  Display 0:
    mDisplayId=0
    mPrimaryDisplayDevice=mumuscreen000(local:111111)
  Display 2:
    mDisplayId=2
    mPrimaryDisplayDevice=mumuscreen001(local:222222)
"""


class _FakeAdb(Adb):
    def __init__(self, package: str):
        self.package = package

    def adb_shell(self, cmd, **kwargs):
        if 'window' in cmd:
            return WINDOW_DISPLAYS
        return DUMPSYS_DISPLAY


def test_resolve_screencap_display_id():
    assert _FakeAdb('com.netease.onmyoji.wyzymnqsd_cps')._resolve_screencap_display_id() == '222222'
    assert _FakeAdb('com.other.package')._resolve_screencap_display_id() == ''
