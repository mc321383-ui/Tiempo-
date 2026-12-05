import unittest

from pc_diagnostics.core import collect_live_metrics, format_bytes, format_text_report


class TestFormatBytes(unittest.TestCase):
    def test_formats_bytes_and_gigabytes(self):
        self.assertEqual(format_bytes(512), "512 B")
        self.assertEqual(format_bytes(1024 ** 3), "1.0 GB")

    def test_none_is_not_available(self):
        self.assertEqual(format_bytes(None), "No disponible")


class TestReports(unittest.TestCase):
    def test_text_report_does_not_include_recommendations_section(self):
        report = format_text_report({"generated_at": "2026-12-05T12:00:00-05:00"})
        self.assertNotIn("RECOMENDACIONES", report)


class TestLiveMetrics(unittest.TestCase):
    def test_live_metrics_contains_realtime_sections(self):
        data = collect_live_metrics(cpu_interval=0.1)
        self.assertIn("generated_at", data)
        self.assertIn("cpu", data)
        self.assertIn("memory", data)
        self.assertIn("disks", data)
        self.assertIn("battery", data)
        self.assertIsInstance(data["disks"], list)
        if data["cpu"]["percent"] is not None:
            self.assertGreaterEqual(data["cpu"]["percent"], 0)
            self.assertLessEqual(data["cpu"]["percent"], 100)


if __name__ == "__main__":
    unittest.main()
