import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class ResourceRootTests(unittest.TestCase):
    def paths(self, resource_root):
        env = os.environ.copy()
        if resource_root is None:
            env.pop("EVARA_RESOURCES_DIR", None)
        else:
            env["EVARA_RESOURCES_DIR"] = str(resource_root)
        code = (
            "from app import main; "
            "print('|'.join(str(getattr(main, name)) for name in "
            "('RESOURCES_DIR','NOTES_DIR','MOODS_DIR','SIGNATURES_DIR','PERSONAL_DIR',"
            "'FOOTPRINTS_FILE','CAROUSEL_DIR','ARTICLES_FILE','MARKDOWN_ARTICLES_DIR',"
            "'MEDIA_DIR','HTML_SCRIPT_ALLOWLIST','PROJECT_CARDS_FILE')))"
        )
        return subprocess.check_output([sys.executable, "-c", code], env=env, text=True).strip().split("|")

    def test_default_and_configured_paths(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            paths = self.paths(root)
            expected = ["", "notes", "moods", "signatures", "personal", "footprints/visits.json",
                        "carousel", "carousel/catalog.json", "articles", "media", "html-script-allowlist.toml", "project_cards.json"]
            self.assertEqual([Path(p) for p in paths], [root / p for p in expected])
        self.assertEqual(Path(self.paths(None)[0]), Path(__file__).resolve().parent.parent / "resources")


if __name__ == "__main__":
    unittest.main()
