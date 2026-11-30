import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from premium import rounded_image,mix
from device import snapshot,gpus
class FinalTests(unittest.TestCase):
    def test_rounded_image(self):
        im=rounded_image(180,90,'#101010','#242424','#454545',22,.8); self.assertEqual(im.size,(180,90)); self.assertEqual(im.getpixel((0,0)),(16,16,16)); self.assertEqual(im.getpixel((90,45)),(36,36,36))
    def test_frost(self):
        self.assertNotEqual(rounded_image(180,90,'#101010','#242424','#454545',22,0).tobytes(),rounded_image(180,90,'#101010','#242424','#454545',22,1).tobytes())
    def test_device_unknown(self):
        with tempfile.TemporaryDirectory() as td,patch('device.gpus',return_value=[]),patch('device.shutil.which',return_value=None):
            d=snapshot(td);self.assertTrue(d['name']);self.assertGreater(d['disk']['total'],0);self.assertEqual(d['gpu'],[]);self.assertEqual(d['tools']['Ollama'],'Không tìm thấy trên PATH')
    def test_nvidia_memory(self):
        with patch('device.shutil.which',return_value='nvidia-smi'),patch('device.run',side_effect=lambda args: 'Test NVIDIA, 8192, 600.1' if args[0]=='nvidia-smi' else ''): self.assertEqual(gpus()[-1]['vram'],'8.0 GiB')
    def test_installer_data_separation(self):
        path=Path(__file__).parent; s=(path/'AI_DEV_STUDIO.iss').read_text(encoding="utf-8");self.assertIn('DefaultDirName={localappdata}\\Programs\\AI Dev Studio',s);self.assertIn('PrivilegesRequired=lowest',s);self.assertNotIn('[UninstallDelete]',s);self.assertIn('dist\\AIDevStudio\\*',s);self.assertIn('OutputBaseFilename=AI_Dev_Studio_V5_Setup',s)
    def test_installer_runs_checks(self):
        path=Path(__file__).parent; s=(path/'BUILD_INSTALLER.bat').read_text(encoding="utf-8");self.assertIn('call BUILD_WINDOWS.bat --no-pause',s);self.assertIn('if errorlevel 1 goto fail',s);self.assertIn('-m unittest -v',(path/'BUILD_WINDOWS.bat').read_text(encoding="utf-8"))
if __name__=='__main__':unittest.main()
