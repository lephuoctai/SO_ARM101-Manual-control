import unittest
from unittest.mock import call, patch

import jog_manual


class ManualPortTests(unittest.TestCase):
    @patch("builtins.print")
    @patch("builtins.input", side_effect=["", "0", "-1", "abc", "8", "com12"])
    @patch("jog_manual.run_port", side_effect=[OSError("busy"), None])
    def test_retry_by_actual_number(self, run, prompt, output):
        jog_manual.main()
        self.assertEqual(run.call_args_list, [call("COM8"), call("COM12")])
        self.assertTrue(any("busy" in str(line) for line in output.call_args_list))

    @patch("builtins.input", return_value="q")
    @patch("jog_manual.run_port")
    def test_cancel(self, run, prompt):
        jog_manual.main()
        run.assert_not_called()
