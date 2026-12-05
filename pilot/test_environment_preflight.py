import unittest
from environment_preflight import preflight


def scene(rects, size=(1672, 1281)):
    return {'size': list(size),
            'assets': [{'id': str(i), 'size': r[2:]} for i, r in enumerate(rects)],
            'layers': [{'asset': str(i), 'rect': r, 'z': 0, 'opacity': 1}
                       for i, r in enumerate(rects)]}


class EnvironmentPreflight(unittest.TestCase):
    def test_rejected_annex(self):
        r = preflight(scene([[0, 0, 1672, 941], [860, 941, 620, 340]]))
        self.assertEqual(r['uncovered_pixels'], 357680)
        self.assertFalse(r['layout_preflight_pass'])

    def test_full_frame(self):
        r = preflight(scene([[0, 0, 1920, 1080]], (1920, 1080)))
        self.assertTrue(r['layout_preflight_pass'])
        self.assertFalse(r['creative_acceptance'])

    def test_overlapping_rectangles_not_double_counted(self):
        r = preflight(scene([[0, 0, 80, 100], [20, 0, 80, 100]], (100, 100)))
        self.assertEqual(r['uncovered_pixels'], 0)
        self.assertFalse(r['layout_preflight_pass'])  # no single native base

    def test_foreground_does_not_hide_gap(self):
        s = scene([[0, 0, 50, 100], [50, 0, 50, 100]], (100, 100))
        s['layers'][1]['z'] = 1
        self.assertEqual(preflight(s)['uncovered_pixels'], 5000)

    def test_partial_opacity_and_scaled_base(self):
        s = scene([[0, 0, 100, 100]], (100, 100))
        s['layers'][0]['opacity'] = .5
        self.assertEqual(preflight(s)['uncovered_pixels'], 10000)
        s['layers'][0]['opacity'] = 1
        s['assets'][0]['size'] = [50, 50]
        self.assertFalse(preflight(s)['layout_preflight_pass'])


if __name__ == '__main__':
    unittest.main()
