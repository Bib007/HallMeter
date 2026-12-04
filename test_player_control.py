import unittest
from unittest.mock import patch
from test_player import TestPlayer

class PlayerTests(unittest.TestCase):
    def test_automatic_sequence_and_watchdog(self):
        p=TestPlayer()
        with patch("test_player.time.monotonic",return_value=100) as clock:
            p.arm("first")
            p.command({"action":"maximum","value":100})
            self.assertEqual(p.command({"action":"auto"})["level"],10)
            for i,expected in enumerate(list(range(10,101,10))+list(range(90,0,-10))):
                clock.return_value=100+i*10
                p.last=clock.return_value
                self.assertEqual(p.current()["level"],expected)
            clock.return_value=291
            p.last=291
            self.assertEqual(p.current()["level"],0)
            p.command({"action":"manual","value":20})
            clock.return_value=295
            self.assertFalse(p.current()["armed"])
            self.assertEqual(p.level,0)

    def test_maximum_and_exclusive_player(self):
        p=TestPlayer()
        with patch("test_player.time.monotonic",return_value=100):
            p.arm("one")
            with self.assertRaises(ValueError):p.arm("two")
            with self.assertRaises(ValueError):p.command({"action":"manual","value":31})
            p.command({"action":"manual","value":10})
            p.disarm("one")
            self.assertEqual(p.level,0)
