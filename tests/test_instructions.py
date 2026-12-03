import os, re, subprocess, sys
from conftest import ROOT


def test_relative_links_exist():
    docs = [ROOT / "README.md", ROOT / "QUICKSTART.md", *ROOT.glob("docs/**/*.md")]
    missing = []
    for d in docs:
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", d.read_text(encoding="utf-8")):
            if not target.startswith("http") and not (d.parent / target).exists():
                missing.append(f"{d.name}: {target}")
    assert not missing, missing


def test_check_prints_fix_on_legacy_console(blank):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    env["PYTHONIOENCODING"] = "cp1252"
    r = subprocess.run([sys.executable, str(blank / "scripts/check_project.py"), "--root", str(blank), "--offline", "--skip-notebooks"],
                       capture_output=True, env=env)
    out = r.stdout.decode("utf-8")
    assert "Cách sửa:" in out, r.stderr.decode("utf-8", "replace")


def test_run_help_and_github_dry_run():
    for args in (["help"], ["github", "--dry-run"]):
        r = subprocess.run([sys.executable, str(ROOT / "run.py"), *args], capture_output=True)
        assert r.returncode == 0, r.stderr.decode("utf-8", "replace")


def test_m1_without_ai_passes(blank):
    import check_project as cp
    (blank / "docs/AI_USAGE_DECLARATION.md").write_text("# Khai báo\n\nKhông sử dụng công cụ AI tạo sinh khi thực hiện bài nộp này.\n", encoding="utf-8")
    with open(blank / "prompts/PROMPT_LOG.md", "a", encoding="utf-8") as f:
        f.write("\nKhông sử dụng công cụ AI tạo sinh.\n")
    assert cp.check_ai(blank, "M1")[0] == cp.OK
