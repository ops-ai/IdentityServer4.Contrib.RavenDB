"""Run the Release suite into a new directory and verify the production project."""
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET

PROJECT = "IdentityServer4.Contrib.RavenDB"


def production_sources():
    root = Path("src") / PROJECT
    tracked = subprocess.check_output(["git", "ls-files", "-z", "src"], text=True).split("\0")
    # This repository has one production project and one test suite. Require an
    # explicit coverage plan before letting another project bypass this gate.
    projects = {path for path in tracked if path.endswith(".csproj")}
    if projects != {f"src/{PROJECT}/{PROJECT}.csproj", f"src/Tests/{PROJECT}.Tests/{PROJECT}.Tests.csproj"}:
        raise ValueError("Update the coverage inventory for the new project layout")
    return {
        Path(path).relative_to(root).as_posix()
        for path in tracked
        if path.startswith(f"src/{PROJECT}/") and path.endswith(".cs")
        and path != f"src/{PROJECT}/Properties/AssemblyInfo.cs"  # assembly attributes only
    }


def read_lines(package):
    lines = {}
    for cls in package.findall("classes/class"):
        path = cls.attrib["filename"].replace("\\", "/")
        for line in cls.findall("lines/line"):
            number, hits = int(line.attrib["number"]), int(line.attrib["hits"])
            if number < 1 or hits < 0:
                raise ValueError("Invalid coverage location")
            key = path, number
            lines[key] = lines.get(key, False) or hits > 0
    return lines


def verify(results, expected):
    # The TRX logger may also make nested copies of the original attachment.
    reports = list(results.glob("*/coverage.cobertura.xml"))
    if len(reports) != 1:
        raise ValueError(f"Expected one fresh Cobertura attachment, found {len(reports)}")
    coverage = ET.parse(reports[0]).getroot()
    packages = coverage.findall("packages/package")
    if len(packages) != 1 or packages[0].get("name") != PROJECT:
        raise ValueError("Missing or unexpected production assembly")

    lines = read_lines(packages[0])
    actual = {location[0] for location in lines}
    if not lines or actual != expected:
        raise ValueError(f"Missing or unexpected coverage sources: {sorted(actual ^ expected)}")
    covered, total = sum(lines.values()), len(lines)
    if (int(coverage.attrib["lines-covered"]), int(coverage.attrib["lines-valid"])) != (covered, total):
        raise ValueError("Cobertura summary disagrees with production line locations")
    branches = int(coverage.attrib["branches-covered"])
    branch_total = int(coverage.attrib["branches-valid"])
    if not 0 <= branches <= branch_total or branch_total == 0:
        raise ValueError("Invalid branch coverage")
    print(f"{PROJECT} lines {covered}/{total} ({covered / total:.2%}), "
          f"branches {branches}/{branch_total} ({branches / branch_total:.2%})")
    if covered * 5 <= total * 4:
        raise ValueError("Production line coverage must exceed 80%")


def verify_tests(results):
    reports = list(results.glob("*.trx"))
    if len(reports) != 1:
        raise ValueError("Expected one TRX from the store test suite")
    counters = ET.parse(reports[0]).find("{*}ResultSummary/{*}Counters")
    total = int(counters.attrib["total"])
    if total <= 0 or total != int(counters.attrib["executed"]) or total != int(counters.attrib["passed"]):
        raise ValueError("Store tests must run without failures or skips")


def run(results):
    expected = production_sources()
    results.mkdir(parents=True, exist_ok=False)
    subprocess.run([
        "dotnet", "test", f"src/{PROJECT}.sln", "-c", "Release", "--no-build", "--no-restore",
        "--results-directory", str(results), "--logger", "trx", "--collect:XPlat Code Coverage",
    ], check=True)
    verify_tests(results)
    verify(results, expected)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
