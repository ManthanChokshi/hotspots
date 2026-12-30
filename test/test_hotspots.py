import os, pathlib, subprocess, sys, tempfile, time, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import hotspots as h


class Hotspots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        self.git("init", "-q")
        self.commit("add readme", {"README.md": 1}, days_ago=90)
        for i in range(4):
            self.commit(f"fix: cart {i}", {"cart.js": i, "price.js": i}, days_ago=4 - i)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, **env):
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args], check=True, env={**os.environ, **env})

    def commit(self, msg, files, days_ago):
        for name, value in files.items():
            (self.repo / name).write_text(f"{value}\n")
        self.git("add", ".")
        when = f"{int(time.time()) - days_ago * 86400} +0000"
        self.git("commit", "-qm", msg, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)

    def test_recent_fixes_rank_first(self):
        ranked = h.score(h.read_log(self.repo, 180), time.time())
        self.assertEqual({p for p, _ in ranked[:2]}, {"cart.js", "price.js"})
        self.assertEqual(ranked[0][1]["fixes"], 4)

    def test_pairs(self):
        self.assertEqual(h.pairs(h.read_log(self.repo, 180))[0][:3], ("cart.js", "price.js", 4))

    def test_window(self):
        self.assertEqual(len(h.read_log(self.repo, 30)), 4)

    def test_names_are_escaped(self):
        self.assertNotIn("<x>", h.page("<x>", 1, [("<x>", dict(heat=1, commits=1, fixes=0, lines=1))], []))


if __name__ == "__main__":
    unittest.main()
