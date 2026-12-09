import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


class StreamlitAppTests(unittest.TestCase):
    def test_timezone_can_be_configured_in_streamlit_secrets(self):
        app = AppTest.from_file(APP)
        app.secrets["DINNER_TIME_ZONE"] = "America/Chicago"
        app.run()
        self.assertFalse(app.exception)
        component = app.get("component_instance")[0]
        self.assertIn("America/Chicago", str(component.proto.json_args))

    def test_invalid_timezone_is_reported(self):
        app = AppTest.from_file(APP)
        app.secrets["DINNER_TIME_ZONE"] = "Invalid/Zone"
        app.run()
        self.assertFalse(app.exception)
        self.assertIn("Invalid DINNER_TIME_ZONE", app.error[0].value)


if __name__ == "__main__":
    unittest.main()
