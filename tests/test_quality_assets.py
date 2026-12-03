import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import quality_assets as setup

class QualityAssetTests(unittest.TestCase):
    def test_download_failure_preserves_existing_and_removes_partial(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / 'weights.ckpt'
            target.write_bytes(b'old')
            with patch.object(setup.urllib.request, 'urlopen', side_effect=OSError('offline')):
                with self.assertRaises(OSError): setup.download('https://example.com', target, md5='wrong')
            self.assertEqual(target.read_bytes(), b'old')
            self.assertFalse(target.with_suffix('.ckpt.partial').exists())

    def test_verified_download_is_reused_and_invalid_download_never_published(self):
        import io
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / 'weights.ckpt'
            expected = hashlib.md5(b'good').hexdigest()
            with patch.object(setup.urllib.request, 'urlopen', return_value=io.BytesIO(b'wrong')):
                with self.assertRaises(RuntimeError): setup.download('https://example.com', target, md5=expected)
            self.assertFalse(target.exists())
            with patch.object(setup.urllib.request, 'urlopen', return_value=io.BytesIO(b'good')):
                setup.download('https://example.com', target, md5=expected)
            with patch.object(setup.urllib.request, 'urlopen') as network:
                setup.download('https://example.com', target, md5=expected)
                network.assert_not_called()

    def test_bandit_training_wrapper_is_normalized_without_weakening_strict_loading(self):
        from anime_dubber.quality_models import bandit_state_dict
        tensor = object()
        self.assertEqual(bandit_state_dict({'state_dict': {'model.band.weight': tensor}}), {'band.weight': tensor})
        self.assertEqual(bandit_state_dict({'band.weight': tensor}), {'band.weight': tensor})
        self.assertEqual(bandit_state_dict({'state_dict': {'model.band.weight': tensor, 'loss_handler.l1_weight': tensor}}), {'band.weight': tensor})
        with self.assertRaises(ValueError): bandit_state_dict({'state_dict': {'model.band.weight': tensor, 'band.bias': tensor}})
