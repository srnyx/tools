import io
import json
import os
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().with_name("Update Gradle Plugins.py")
GALAXY = 'id("xyz.srnyx.gradle-galaxy") version "1.0.0"'
SHADOW = 'id("com.gradleup.shadow") version "8.0.0"'


def metadata(version):
    return io.BytesIO(f"<metadata><versioning><release>{version}</release></versioning></metadata>".encode())


class UpdatePluginsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        self.config = {"parent_folder_path": "projects", "excluded_categories": ["skip"]}
        request = patch("urllib.request.urlopen")
        self.urlopen = request.start()
        self.addCleanup(request.stop)

    def project(self, name, content):
        path = Path("projects", name, "build.gradle.kts")
        path.parent.mkdir(parents=True)
        path.write_text(content)
        return path

    def update(self):
        Path("config.json").write_text(json.dumps(self.config))
        with redirect_stdout(io.StringIO()):
            runpy.run_path(str(SCRIPT), run_name="__main__")

    def test_look_up_each_used_plugin_once(self):
        first = self.project("apps/one", GALAXY)
        second = self.project("apps/two", GALAXY + " apply false")
        excluded = self.project("skip/three", SHADOW)
        self.urlopen.return_value = metadata("4.0.0")
        self.update()
        self.assertEqual(first.read_text(), GALAXY.replace("1.0.0", "4.0.0"))
        self.assertEqual(second.read_text(), first.read_text() + " apply false")
        self.assertEqual(excluded.read_text(), SHADOW)
        self.urlopen.assert_called_once()
        self.assertEqual(
            self.urlopen.call_args[0][0],
            "https://plugins.gradle.org/m2/xyz/srnyx/gradle-galaxy/"
            "xyz.srnyx.gradle-galaxy.gradle.plugin/maven-metadata.xml",
        )

    def test_mixed_versions_and_legacy_shadow_ids(self):
        self.config["versions"] = {"gradle_galaxy": "2.0.0"}
        paths = [
            self.project(f"apps/{i}", GALAXY + "\n" + SHADOW.replace("com.gradleup", prefix))
            for i, prefix in enumerate(("com.github.johnrengelman", "io.github.goooler", "com.gradleup"))
        ]
        self.urlopen.return_value = metadata("9.6.1")
        self.update()
        for path in paths:
            self.assertEqual(
                path.read_text(), GALAXY.replace("1.0.0", "2.0.0") + "\n" + SHADOW.replace("8.0.0", "9.6.1")
            )
        self.urlopen.assert_called_once()
        self.assertIn("/com/gradleup/shadow/", self.urlopen.call_args[0][0])

    def test_pinned_versions_work_offline(self):
        self.config["versions"] = {"gradle_galaxy": "1.3.1", "shadow": "8.3.2"}
        path = self.project("apps/one", GALAXY + "\n" + SHADOW)
        self.update()
        self.assertEqual(
            path.read_text(), GALAXY.replace("1.0.0", "1.3.1") + "\n" + SHADOW.replace("8.0.0", "8.3.2")
        )
        self.urlopen.assert_not_called()

    def test_extra_plugins_are_opt_in(self):
        self.config["extra_plugins"] = ["org.example.plugin", "org.example.pinned"]
        self.config["versions"] = {"org.example.pinned": "2.1"}
        other = 'id("org.other.plugin") version "1.0"'
        pinned = 'id("org.example.pinned") version "2.0+build.4"'
        path = self.project(
            "apps/one", 'id("org.example.plugin") version "1.0-rc1"\n' + other + "\n" + pinned
        )
        self.urlopen.return_value = metadata("1.1")
        self.update()
        self.assertEqual(
            path.read_text(),
            'id("org.example.plugin") version "1.1"\n' + other + "\n" + pinned.replace("2.0+build.4", "2.1"),
        )
        self.urlopen.assert_called_once()

    def test_skip_comments_snapshots_and_variables(self):
        content = "\n".join(
            [
                "// " + GALAXY,
                "/*\n" + SHADOW + "\n*/",
                'val example = """' + GALAXY + '"""',
                GALAXY.replace("1.0.0", "a8227b9"),
                GALAXY.replace("1.0.0", "1.0.0-SNAPSHOT"),
                SHADOW.replace("8.0.0", "8.0.+"),
                SHADOW.replace("8.0.0", "$shadowVersion"),
            ]
        )
        path = self.project("apps/one", content)
        self.update()
        self.assertEqual(path.read_text(), content)
        self.urlopen.assert_not_called()

    def test_preserve_spacing_comments_and_line_endings(self):
        path = self.project("apps/one", "")
        content = (
            "plugins {\n    " + GALAXY.replace(" version ", "  version  ") + " // required\n}\n"
        ).encode()
        path.write_bytes(content)
        self.urlopen.return_value = metadata("2.0.0")
        self.update()
        self.assertEqual(path.read_bytes(), content.replace(b"1.0.0", b"2.0.0"))

    def test_failed_lookup_leaves_all_files_untouched(self):
        first = self.project("apps/one", GALAXY)
        second = self.project("apps/two", SHADOW)
        for failure in (TimeoutError(), io.BytesIO(b"<metadata/>"), io.BytesIO(b"bad XML"), metadata('1.0"')):
            with self.subTest(failure=failure):
                self.urlopen.side_effect = [metadata("4.0.0"), failure]
                with self.assertRaises(SystemExit):
                    self.update()
                self.assertEqual(first.read_text(), GALAXY)
                self.assertEqual(second.read_text(), SHADOW)
