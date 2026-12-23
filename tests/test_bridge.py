import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bridge
class BridgeTests(unittest.TestCase):
    def test_doctor_is_read_only(self):
        result=bridge.doctor();self.assertFalse(result['remote_listener']);self.assertIn('ready',result)
    def test_only_named_operations(self):
        self.assertEqual(set(bridge.COMMANDS),{'doctor','notepad-demo','calculator-demo','browser-demo','office-demo','audio-devices'})
    def test_windows_gate(self):
        if sys.platform!='win32':
            with self.assertRaises(RuntimeError):bridge.windows_only()
if __name__=='__main__':unittest.main()
