"""Tests for the links file the build keeps (flows/flows.links.json): new and updated entries, what is kept, and files left alone."""

import json
import os
import tempfile
import unittest
from collections.abc import Mapping
from pathlib import Path

from flowkit import Json
from flowkit.build.links import BUILD_COMMAND, LinkedFlow, update_links

ID_BUILT = "9b898176-5724-5bb8-8793-4f4962f3f13e"
ID_MANUAL = "0f5b3c2a-1d4e-4f6a-9b8c-7d6e5f4a3b2c"


def flow(name: str, description: str = "", id_: str = ID_BUILT) -> LinkedFlow:
    """A built flow named `name`, linked to out/<name>/flow.json."""
    return LinkedFlow(id=id_, name=name, file=f"out/{name}/flow.json", description=description)


class LinksFileTest(unittest.TestCase):
    """update_links() on a file in a temporary folder: what is written, kept, or left alone."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "flows.links.json"

    def write(self, text: str) -> None:
        """Writes `text` as the links file."""
        self.path.write_bytes(text.encode("utf-8"))

    def read(self) -> Mapping[str, Json]:
        """The links file as parsed JSON, an object."""
        loaded: Json = json.loads(self.path.read_bytes().decode("utf-8"))
        assert isinstance(loaded, Mapping)
        return loaded

    def entries(self) -> list[Json]:
        """The entries of the links file's flows list."""
        flows = self.read()["flows"]
        assert isinstance(flows, list)
        return flows

    def test_a_new_file_gets_the_built_flows(self):
        result = update_links(self.path, [flow("Overdue", "Daily reminder")])
        self.assertTrue(result.changed)
        self.assertEqual(result.flows, 1)
        self.assertIsNone(result.warning)
        self.assertEqual(
            self.read(),
            {
                "buildCommand": BUILD_COMMAND,
                "flows": [
                    {
                        "id": ID_BUILT,
                        "name": "Overdue",
                        "file": "out/Overdue/flow.json",
                        "description": "Daily reminder",
                    }
                ],
            },
        )
        self.assertTrue(self.path.read_bytes().endswith(b"}\n"))
        self.assertNotIn(b"\r", self.path.read_bytes())

    def test_a_flow_without_a_description_gets_no_description_key(self):
        update_links(self.path, [flow("Overdue")])
        self.assertEqual(self.read()["flows"], [{"id": ID_BUILT, "name": "Overdue", "file": "out/Overdue/flow.json"}])

    def test_an_entry_with_the_same_id_is_updated_and_keeps_its_extra_keys(self):
        self.write(
            json.dumps(
                {
                    "buildCommand": "pnpm flows:build",
                    "formatVersion": 2,
                    "flows": [{"id": ID_BUILT, "name": "Old", "file": "old/flow.json", "owner": "team"}],
                }
            )
        )
        update_links(self.path, [flow("Overdue", "Daily")])
        self.assertEqual(
            self.read(),
            {
                "buildCommand": "pnpm flows:build",
                "formatVersion": 2,
                "flows": [
                    {
                        "id": ID_BUILT,
                        "name": "Overdue",
                        "file": "out/Overdue/flow.json",
                        "owner": "team",
                        "description": "Daily",
                    }
                ],
            },
        )

    def test_an_empty_description_is_removed_from_an_entry(self):
        self.write(json.dumps({"flows": [{"id": ID_BUILT, "name": "Old", "file": "x", "description": "stale"}]}))
        update_links(self.path, [flow("Overdue")])
        self.assertEqual(self.read()["flows"], [{"id": ID_BUILT, "name": "Overdue", "file": "out/Overdue/flow.json"}])

    def test_entries_for_other_ids_are_kept_untouched_and_the_list_is_sorted(self):
        manual = {"id": ID_MANUAL, "name": "alpha", "file": "out/Other/flow.json", "note": "linked by hand"}
        self.write(json.dumps({"flows": [{"id": ID_BUILT, "name": "Zeta", "file": "z"}, manual]}))
        update_links(self.path, [flow("Beta")])
        self.assertEqual(
            self.read(),
            {
                "buildCommand": BUILD_COMMAND,
                "flows": [
                    manual,
                    {"id": ID_BUILT, "name": "Beta", "file": "out/Beta/flow.json"},
                ],
            },
        )

    def test_a_new_flow_is_added_in_name_order_ignoring_case(self):
        self.write(
            json.dumps({"buildCommand": BUILD_COMMAND, "flows": [{"id": ID_MANUAL, "name": "charlie", "file": "c"}]})
        )
        result = update_links(self.path, [flow("Bravo", id_=ID_BUILT)])
        self.assertEqual(result.flows, 2)
        names = [entry.get("name") for entry in self.entries() if isinstance(entry, Mapping)]
        self.assertEqual(names, ["Bravo", "charlie"])

    def test_a_missing_buildcommand_is_added_first_and_an_existing_one_is_kept(self):
        self.write(json.dumps({"flows": []}))
        update_links(self.path, [flow("Overdue")])
        self.assertTrue(self.path.read_text(encoding="utf-8").startswith('{\n  "buildCommand": "pnpm flows:build"'))

        self.write(json.dumps({"buildCommand": "make flows", "flows": []}))
        update_links(self.path, [flow("Overdue")])
        self.assertEqual(self.read()["buildCommand"], "make flows")

    def test_invalid_json_is_not_touched(self):
        broken = '{"flows": [ oops'
        self.write(broken)
        result = update_links(self.path, [flow("Overdue")])
        self.assertFalse(result.changed)
        self.assertIn("not valid JSON", result.warning or "")
        self.assertEqual(self.path.read_bytes().decode("utf-8"), broken)

    def test_a_file_of_another_shape_is_not_touched(self):
        self.write('{"flows": 3}')
        result = update_links(self.path, [flow("Overdue")])
        self.assertFalse(result.changed)
        self.assertIn("not in the links format", result.warning or "")
        self.assertEqual(self.path.read_bytes().decode("utf-8"), '{"flows": 3}')

    def test_unchanged_content_is_not_written(self):
        update_links(self.path, [flow("Overdue", "Daily")])
        os.utime(self.path, (1_000_000, 1_000_000))
        result = update_links(self.path, [flow("Overdue", "Daily")])
        self.assertFalse(result.changed)
        self.assertEqual(result.flows, 1)
        self.assertEqual(self.path.stat().st_mtime, 1_000_000)
