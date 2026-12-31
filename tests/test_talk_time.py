"""Check elapsed-time cues against fixed GTK theme colors."""

import configparser
import unittest

from pympress import talk_time, util
from gi.repository import Gtk


@unittest.skipUnless(Gtk.init_check([])[0], 'Requires a GTK display')
class TestTimeLabelColorer(unittest.TestCase):
    """Check the rendered color and blink class at each transition."""

    def make_timer(self, settings=''):
        """Load packaged defaults before applying user settings."""
        config = configparser.ConfigParser(delimiters=('=',))
        config.read(str(util.get_default_config()))
        config.read_string('[talk-time]\n' + settings)
        label = Gtk.Label()
        self.style = label.get_style_context()
        css = Gtk.CssProvider()
        css.load_from_data(b'* {color: #000} .ett-reached {color: #00f000} '
                           b'.ett-info {color: #f07800} .ett-warn {color: #f00000}')
        self.style.add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.timer = talk_time.TimeLabelColorer(label, config)


    def check_cue(self, offset, rgb, blink=False):
        """Check one point relative to the estimated end."""
        self.timer.update_time_color(-offset)
        actual = self.style.get_color(Gtk.StateType.NORMAL)
        self.assertEqual(actual.to_string(), 'rgb({},{},{})'.format(*rgb))
        self.assertEqual(self.style.has_class('time-warn'), blink)


    def test_defaults(self):
        """Keep the original fades and both half-open blink intervals."""
        self.make_timer()
        self.check_cue(-300, (0, 0, 0))
        self.check_cue(-150, (0, 120, 0))
        self.check_cue(0, (0, 240, 0), True)
        self.check_cue(5, (8, 236, 0))
        self.check_cue(150, (240, 120, 0))
        self.check_cue(300, (240, 0, 0), True)
        self.check_cue(310, (240, 0, 0))


    def test_custom_ranges(self):
        """Reach green, orange and red at 18, 20 and 22 minutes in a 20-minute talk."""
        self.make_timer('green = -5:00 to -2:00\norange = -120 to 0\nred = 0 to 2:00\nblink = -10 to 10')
        self.check_cue(-120, (0, 240, 0))
        self.check_cue(-60, (120, 180, 0))
        self.check_cue(-10, (220, 130, 0), True)
        self.check_cue(0, (240, 120, 0), True)
        self.timer.default_color()
        self.assertFalse(self.style.has_class('time-warn'))
        self.check_cue(10, (240, 110, 0))
        self.check_cue(120, (240, 0, 0))


    def test_steps_and_gaps(self):
        """Hold the previous color across gaps and skip empty entries."""
        self.make_timer('green = -0:30\norange =\nred = +5\nblink =')
        self.check_cue(-30.25, (0, 0, 0))
        self.check_cue(-30, (0, 240, 0))
        self.check_cue(0, (0, 240, 0))
        self.check_cue(5, (240, 0, 0))


    def test_blink_only(self):
        """Allow blinking even when all three colors are disabled."""
        self.make_timer('green =\norange =\nred =')
        self.check_cue(0, (0, 0, 0), True)
        self.check_cue(5, (0, 0, 0))


    def test_invalid_ranges(self):
        """Ignore malformed, reversed or overlapping entries without losing valid cues."""
        with self.assertLogs('pympress.talk_time', 'WARNING'):
            self.make_timer('orange = -10 to 5\nred = 10 to 1\nblink = 1:60 to 2:00, 5%, 1 to 2')
        self.check_cue(1, (0, 240, 0), True)
        self.check_cue(2, (0, 240, 0))
        self.check_cue(300, (0, 240, 0))
