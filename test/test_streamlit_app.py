import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


class StreamlitAppTests(unittest.TestCase):
    def test_timezone_can_be_configured_in_streamlit_secrets(self):
        app = AppTest.from_file(APP)
        app.secrets["DINNER_TIME_ZONE"] = "America/Chicago"
        app.secrets["pin_sheet"] = {"spreadsheet_id": "test-sheet", "worksheet": "PINs"}
        app.secrets["gcp_service_account"] = {"type": "service_account"}
        app.secrets["invitations"] = {"Hima": "h" * 24, "Mouni": "m" * 24, "M K": "k" * 24}
        sheet = MagicMock()
        sheet.get.return_value = [["name", "salt", "pin_hash"], ["Hima"], ["Mouni"], ["M K"]]
        with patch("gspread.service_account_from_dict") as service:
            service.return_value.open_by_key.return_value.worksheet.return_value = sheet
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

    def test_missing_pin_configuration_fails_closed(self):
        app = AppTest.from_file(APP).run()
        self.assertFalse(app.exception)
        self.assertIn("PIN protection is not configured", app.error[0].value)
        self.assertEqual(len(app.get("component_instance")), 0)


if __name__ == "__main__":
    unittest.main()
