import json
import re
from pathlib import Path

PLUGIN = Path(__file__).parents[1] / "plugins" / "story-tools"
SKILL = (PLUGIN / "skills" / "story-tools" / "SKILL.md").read_text()
BUILD = (PLUGIN / "build.sh").read_text()


def test_plugin_name_matches_folder():
    assert json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["name"] == PLUGIN.name


def test_every_guide_the_skill_names_is_packed():
    guides = re.findall(r"library/([a-z-]+)/guide\.md", SKILL)
    assert len(guides) == 8
    for g in guides:
        assert g.removeprefix("sw-") in BUILD


def test_outside_files_come_from_fixed_versions():
    gets = re.findall(r"^get \S+ (\S+)", BUILD, re.M)
    assert len(gets) == 2 and all(re.fullmatch(r"[0-9a-f]{40}", c) for c in gets)
