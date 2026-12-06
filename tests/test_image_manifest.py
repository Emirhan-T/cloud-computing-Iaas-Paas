import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('fix_image', Path(__file__).resolve().parents[1] / 'deploy/paas/fix-image-format.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ManifestTests(unittest.TestCase):
    def test_mixed_types_keep_blob_references(self):
        original = {'schemaVersion': 2, 'mediaType': module.OCI_MANIFEST,
                    'config': {'mediaType': module.OCI_CONFIG, 'digest': 'sha256:config', 'size': 250},
                    'layers': [{'mediaType': typ, 'digest': 'sha256:' + str(i), 'size': 100+i}
                               for i, typ in enumerate([module.OCI_LAYER, module.DOCKER_LAYER])]}
        fixed = module.normalize(original)
        self.assertEqual(fixed['config'], original['config'])
        self.assertEqual([x['digest'] for x in fixed['layers']], [x['digest'] for x in original['layers']])
        self.assertEqual([x['size'] for x in fixed['layers']], [x['size'] for x in original['layers']])
        self.assertTrue(all(x['mediaType'] == module.OCI_LAYER for x in fixed['layers']))
        self.assertEqual(original['layers'][1]['mediaType'], module.DOCKER_LAYER)
        self.assertEqual(module.normalize(fixed), fixed)
        original['layers'][0]['mediaType'] = 'application/unknown'
        with self.assertRaises(ValueError):
            module.normalize(original)
