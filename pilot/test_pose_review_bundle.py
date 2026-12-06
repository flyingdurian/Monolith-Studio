import tempfile, unittest
from pathlib import Path
from pose_review_bundle import build
from run_pose_review import verify_pose

class PoseReviewBundle(unittest.TestCase):
    def test_wrong_input_pin_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'base.zip';seat=root/'seat.zip';out=root/'out.zip'
            base.write_bytes(b'wrong base');seat.write_bytes(b'wrong seat')
            with self.assertRaisesRegex(ValueError,'Exact original archive pins'):
                build(base,seat,out,'a'*40)
            self.assertFalse(out.exists())
    def test_immutable_output_and_bad_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'out.zip';out.write_bytes(b'original')
            with self.assertRaisesRegex(ValueError,'Immutable output'):
                build(root/'x',root/'y',out,'a'*40)
            self.assertEqual(out.read_bytes(),b'original')
            with self.assertRaisesRegex(ValueError,'Exact source revision'):
                build(root/'x',root/'y',root/'new.zip','latest')
            self.assertFalse((root/'new.zip').exists())
    def test_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):verify_pose(tmp)

if __name__=='__main__':unittest.main()
