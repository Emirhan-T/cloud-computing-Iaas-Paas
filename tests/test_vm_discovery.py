import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "deploy/iaas/find_vm.py"
spec = importlib.util.spec_from_file_location("vm_discovery", MODULE_PATH)
discovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discovery)


class VmDiscoveryTests(unittest.TestCase):
    def test_string_quotas_and_zone_restrictions(self):
        sku = {
            "name": "Standard_B1ms", "family": "standardBSFamily",
            "resourceType": "virtualMachines", "locations": ["ItalyNorth"],
            "locationInfo": [{"location": "ItalyNorth", "zones": ["1", "2"]}],
            "capabilities": [{"name": "vCPUs", "value": "1"},
                             {"name": "MemoryGB", "value": "2"}],
            "restrictions": [{"type": "Zone", "restrictionInfo": {
                "locations": ["ItalyNorth"], "zones": ["2"]}}],
        }
        denied = {**sku, "name": "denied-location", "restrictions": [
            {"type": "Location", "values": ["ItalyNorth"]}]}
        no_quota = {**sku, "name": "zero-quota", "family": "zeroFamily"}

        def quotas(region):
            return region, {
                "standardbsfamily": {"limit": "4", "currentValue": "0"},
                "zerofamily": {"limit": "0", "currentValue": "0"},
            }

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "bulut-all-skus.json").write_text(json.dumps([sku, denied, no_quota]))
            with patch.object(discovery, "quota_for", side_effect=quotas), \
                    patch.object(discovery, "Path", side_effect=lambda path: root / Path(path).name), \
                    contextlib.redirect_stdout(io.StringIO()):
                discovery.main()
            candidates = json.loads((root / "bulut-vm-candidates.json").read_text())
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["name"], "Standard_B1ms")
        self.assertEqual(candidates[0]["zones"], ["1"])
        self.assertEqual(candidates[0]["region"], "italynorth")


if __name__ == "__main__":
    unittest.main()
