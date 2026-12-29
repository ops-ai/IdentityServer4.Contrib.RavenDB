from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from check_coverage import PROJECT, run, verify, verify_tests


class CoverageTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.results = Path(temp.name)
        self.report = self.results / "run" / "coverage.cobertura.xml"
        self.report.parent.mkdir()
        self.sources = {"Stores/Grant.cs"}

    def write(self, hits, project=PROJECT):
        root = ET.Element("coverage", {"branches-covered": "1", "branches-valid": "2"})
        package = ET.SubElement(ET.SubElement(root, "packages"), "package", name=project)
        cls = ET.SubElement(ET.SubElement(package, "classes"), "class", filename="Stores\\Grant.cs")
        lines = ET.SubElement(cls, "lines")
        for number, count in hits:
            ET.SubElement(lines, "line", number=str(number), hits=str(count))
        root.set("lines-valid", str(len({number for number, _ in hits})))
        root.set("lines-covered", str(len({number for number, count in hits if count})))
        ET.ElementTree(root).write(self.report)

    def test_exact_threshold_rejected_even_with_duplicate_hits(self):
        self.write([(1, 1), (2, 1), (3, 1), (4, 1), (5, 0), (1, 5)])
        with self.assertRaisesRegex(ValueError, "exceed"):
            verify(self.results, self.sources)

    def test_any_hit_counts_and_above_threshold_passes(self):
        self.write([(1, 0), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 0)])
        verify(self.results, self.sources)

    def test_incomplete_or_unrelated_report_fails(self):
        with self.assertRaisesRegex(ValueError, "attachment"):
            verify(self.results, self.sources)
        self.write([])
        with self.assertRaisesRegex(ValueError, "sources"):
            verify(self.results, self.sources)
        self.write([(1, 1)], "Other")
        with self.assertRaisesRegex(ValueError, "assembly"):
            verify(self.results, self.sources)
        self.write([(1, 1)])
        with self.assertRaisesRegex(ValueError, "sources"):
            verify(self.results, self.sources | {"Missing.cs"})

    def test_inconsistent_or_duplicate_report_fails(self):
        self.write([(1, 1)])
        self.report.write_text(self.report.read_text().replace('lines-valid="1"', 'lines-valid="2"'))
        with self.assertRaisesRegex(ValueError, "summary"):
            verify(self.results, self.sources)
        duplicate = self.results / "second" / self.report.name
        duplicate.parent.mkdir()
        duplicate.write_bytes(self.report.read_bytes())
        with self.assertRaisesRegex(ValueError, "attachment"):
            verify(self.results, self.sources)

    def test_empty_failed_or_skipped_run_fails(self):
        with self.assertRaisesRegex(ValueError, "TRX"):
            verify_tests(self.results)
        for total, executed, passed in [(0, 0, 0), (5, 5, 4), (5, 4, 4)]:
            (self.results / "suite.trx").write_text(
                f'<TestRun><ResultSummary><Counters total="{total}" executed="{executed}" '
                f'passed="{passed}"/></ResultSummary></TestRun>')
            with self.assertRaisesRegex(ValueError, "failures or skips"):
                verify_tests(self.results)

    def test_existing_directory_cannot_supply_stale_evidence(self):
        self.write([(1, 1)])
        with patch("check_coverage.production_sources", return_value=self.sources):
            with self.assertRaises(FileExistsError):
                run(self.results)
