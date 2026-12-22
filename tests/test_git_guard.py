import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

GUARD = pathlib.Path(__file__).resolve().parent.parent / "hooks" / "git_guard.py"


spec = importlib.util.spec_from_file_location("git_guard", GUARD)
git_guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(git_guard)


def denied(command, tool="Bash", cwd=None):
    return git_guard.blocked_reason(command, str(cwd or tempfile.gettempdir()), tool == "PowerShell") is not None


def run_hook(stdin):
    return subprocess.run([sys.executable, str(GUARD)], input=stdin, capture_output=True, text=True, check=True).stdout


class GuardCase(unittest.TestCase):
    def assert_denied(self, *commands, **kw):
        for command in commands:
            with self.subTest(command=command, **kw):
                self.assertTrue(denied(command, **kw))

    def assert_allowed(self, *commands, **kw):
        for command in commands:
            with self.subTest(command=command, **kw):
                self.assertFalse(denied(command, **kw))


class HookProtocol(unittest.TestCase):
    def test_denies_on_stdout_and_stays_silent_otherwise(self):
        call = {"tool_name": "PowerShell", "tool_input": {"command": "& C:\\Git\\bin\\Git.exe reset --hard"}}
        out = json.loads(run_hook(json.dumps(call)))["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("reset --hard", out["permissionDecisionReason"])
        call["tool_input"]["command"] = "GIT status"
        self.assertEqual(run_hook(json.dumps(call)), "")
        self.assertEqual(run_hook("not json"), "")


class DestructiveCommands(GuardCase):
    def test_direct_commands(self):
        self.assert_denied(
            "git reset --hard",
            "git push -f",
            "git push origin +main",
            "git clean -fd",
            "git branch -D old",
            "git checkout .",
            "git restore .",
            "git checkout --theirs .",
            "git stash clear",
            "git commit --no-verify -m x",
            "GIT reset --hard",
            "GIT=1 git status && git reset --hard",
        )

    def test_everyday_commands_stay_allowed(self):
        self.assert_allowed(
            "git status && git log",
            "git push origin feature 2>&1 | tail -3",
            "git clean -n",
            "git branch -d merged",
            "git switch main",
            "git switch -c feature",
            "git restore --staged .",
            "git checkout main -- file.txt",
            "rg 'git reset --hard' docs",
            'cd "$UNSET_VAR" && git push origin main',
        )

    def test_switch_branch_and_dot_slash_spellings(self):
        self.assert_denied(
            "git switch -f main",
            "git switch --force main",
            "git switch --discard-changes main",
            "git branch -d --force feat",
            "git branch --delete -f feat",
            "git checkout ./",
            "git checkout -- ./",
            "git restore ./",
            "git restore ./*",
        )


    def test_attached_redirects_do_not_hide_the_flag(self):
        self.assert_denied(
            "git reset --hard>log.txt",
            "git reset --hard>>log.txt 2>&1",
            "git reset --hard<in.txt",
            "git push --force&>log.txt",
            "git clean -fdx>clean.log",
            "git restore .>log.txt",
            'git commit -m ">" --no-verify',
            "2>err.txt git reset --hard",
        )
        self.assert_denied("git reset --hard>$null", "git reset --hard *>$null", tool="PowerShell")
        self.assert_allowed("git log>--force", "git diff HEAD~2>out.patch", 'git commit -m "a -> b"')

    def test_values_attached_to_short_options_are_not_flags(self):
        self.assert_allowed(
            'git commit -m"final"',
            'git commit -am"notes"',
            "git commit -uno -m x",
            'git checkout -b"fix"',
            'git switch -c"feature"',
            'git push -o"draft" origin feature',
        )
        self.assert_denied('git commit -nm"my change"', "git commit -anm x", "git push -uf origin x")


class MultiLine(GuardCase):
    def test_every_line_is_checked(self):
        self.assert_denied(
            "git status\ngit reset --hard",
            "cd src\ngit add -A\ngit push --force",
            "git push \\\n  --force origin x",
            "# don't lose work\ngit reset --hard\n# isn't safe",
            "cat <<'EOF' > note.txt\nhello\nEOF\ngit reset --hard",
        )
        self.assert_denied("git status\r\ngit reset --hard", "git push `\r\n  --force", tool="PowerShell")

    def test_commit_messages_may_mention_blocked_commands(self):
        self.assert_allowed(
            "git commit -F - <<'EOF'\ndocs: explain\n\ngit reset --hard is blocked\nEOF",
            "git commit -m \"$(cat <<'EOF'\ndocs: \"why\"\n\ngit reset --hard\n\"--no-verify\" is blocked\nEOF\n)\"",
            'git commit -m "fix: x\n\ngit reset --hard is blocked"',
            'git commit -m "say \\"git reset --hard\\" is blocked"',
        )
        self.assert_allowed(
            "git commit -m @'\ndocs: it's explained\n\ngit reset --hard is blocked\n'@",
            'git commit -m "say `"git reset --hard`" is blocked"',
            tool="PowerShell",
        )


class Wrappers(GuardCase):
    def test_one_level_shell_wrappers(self):
        self.assert_denied(
            'bash -c "git reset --hard"',
            "bash -lc 'cd x && git push --force'",
            "env FOO=1 git reset --hard",
            'pwsh -NoProfile -Command "git reset --hard"',
            'cmd /c "git reset --hard"',
        )
        self.assert_denied(
            "env -i git reset --hard",
            "env -u HOME git reset --hard",
            "/usr/bin/env git reset --hard",
            "sudo -E git reset --hard",
            "sudo -u root git reset --hard",
            "timeout 60 git push --force",
            "timeout -k 5 60 git push --force",
        )
        self.assert_allowed("sudo -u root git status", "command -v git", "timeout 60 git push")
        self.assert_allowed('bash -c "git status"', 'pwsh -Command "git log"', "bash script.sh")


    def test_groups_and_blocks(self):
        self.assert_denied(
            "(cd sub && git reset --hard)",
            "{ git reset --hard; }",
            "if git diff --quiet; then git reset --hard; fi",
            "for d in a b; do git -C $d reset --hard; done",
            "! git push --force",
            "git push origin $(git branch --show-current) --force",
        )
        self.assert_denied(
            "if ($?) { git reset --hard }",
            "1..2 | ForEach-Object { git reset --hard }",
            tool="PowerShell",
        )
        self.assert_allowed("(cd sub && git status)", "git show HEAD@{1}", "git log --format='(%h)' (x)")


class ProtectedMain(GuardCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = pathlib.Path(cls.tmp.name).resolve()
        for name in ("prot", "free"):
            repo = cls.root / name
            subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        subprocess.run(["git", "-C", str(cls.root / "prot"), "config", "guard.protectMain", "true"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_push_to_main_from_inside_the_repo(self):
        prot = self.root / "prot"
        self.assert_denied("git push", "git push origin main", "git push origin 2>&1", "git push origin HEAD > log.txt", "git push origin @", cwd=prot)
        self.assert_allowed("git push origin feature", cwd=prot)

    def test_push_after_changing_directory(self):
        prot = (self.root / "prot").as_posix()
        self.assert_denied(
            f"cd {prot} && git push origin main",
            f"cd {prot}\ngit push origin main",
            f"git -C {prot} push origin main",
            f"git --git-dir {prot}/.git push origin main",
            f"git --git-dir={prot}/.git push origin main",
            "cd prot && git push origin main",
            cwd=self.root,
        )
        self.assert_denied(
            f"set-location {prot}; git push origin main",
            f"Push-Location -LiteralPath '{prot}'; git push origin main",
            f"sl {prot}; git push origin main",
            cwd=self.root,
            tool="PowerShell",
        )

    def test_dash_c_only_applies_to_its_own_call(self):
        prot, free = (self.root / "prot"), (self.root / "free")
        self.assert_denied(f"git -C {free.as_posix()} status && git push origin main", cwd=prot)
        self.assert_allowed(f"git -C {prot.as_posix()} status && git push origin main", cwd=free)

    @unittest.skipUnless(os.name == "nt", "Windows path spellings")
    def test_windows_paths(self):
        prot = self.root / "prot"
        git_bash = "/" + prot.drive[0].lower() + prot.as_posix()[2:]
        self.assert_denied(
            f'cd "{prot}" && git push origin main',
            f"cd {git_bash} && git push origin main",
            f"git -C {git_bash} push origin main",
            cwd=self.root,
        )
        self.assert_denied(
            f"cd {prot}; git push origin main",
            f"git -C {prot} push origin main",
            r"& C:\Git\bin\Git.exe reset --hard",
            r'& "C:\Program Files\Git\cmd\git.exe" reset --hard',
            cwd=self.root,
            tool="PowerShell",
        )


if __name__ == "__main__":
    unittest.main()
