import unittest
from types import SimpleNamespace
import numpy as np
from PIL import Image
from core.color_ops import (rgb_to_lab, deltaE76, deltaE2000, nearest_tailwind,
                            contrast_ratio, ideal_text_color, hex_to_rgb, rgb_to_hex)
from core.extractor import kmeans_colors


class ColorTests(unittest.TestCase):
    def test_hex_round_trip(self):
        self.assertEqual(rgb_to_hex(hex_to_rgb('#14b8a6')), '#14b8a6')

    def test_lab_conventional_units(self):
        lab = rgb_to_lab(np.array([[0,0,0], [255,255,255], [255,0,0]]))
        np.testing.assert_allclose(lab[:2], [[0,0,0],[100,0,0]], atol=.1)
        np.testing.assert_allclose(lab[2], [53.24,80.09,67.20], atol=.2)

    def test_delta_e_76(self):
        np.testing.assert_allclose(deltaE76([[0,0,0]], [[0,3,4]]), [[5]])

    def test_ciede2000_reference_pairs(self):
        # Sharma, Wu and Dalal (2005), supplementary CIEDE2000 test data.
        cases = [([50,2.6772,-79.7751],[50,0,-82.7485],2.0425),
                 ([50,3.1571,-77.2803],[50,0,-82.7485],2.8615),
                 ([50,2.8361,-74.0200],[50,0,-82.7485],3.4412),
                 ([50,0,0],[50,-1,2],2.3669),
                 ([50,2.49,-.001],[50,-2.49,.0011],7.2195)]
        for a,b,expected in cases:
            with self.subTest(a=a,b=b):
                self.assertAlmostEqual(float(deltaE2000([a],[b])[0,0]),expected,places=4)
                self.assertAlmostEqual(float(deltaE2000([b],[a])[0,0]),expected,places=4)

    def test_pairwise_identity_and_symmetry(self):
        values = np.array([[0,0,0],[100,0,0],[50,80,-30],[20,-10,50]])
        d = deltaE2000(values,values)
        np.testing.assert_allclose(d,d.T,atol=1e-10)
        np.testing.assert_allclose(d.diagonal(),0,atol=1e-10)

    def test_tailwind_exact_match(self):
        entries = [SimpleNamespace(name='red',shade=600,hex='#dc2626'),
                   SimpleNamespace(name='teal',shade=400,hex='#2dd4bf')]
        lab = rgb_to_lab(np.array([hex_to_rgb(x.hex) for x in entries]))
        for method in ('DE76','DE2000'):
            match = nearest_tailwind((220,38,38),entries,lab,method)
            self.assertEqual(match.name,'red')
            self.assertAlmostEqual(match.deltaE,0)

    def test_contrast(self):
        self.assertAlmostEqual(contrast_ratio((0,0,0),(255,255,255)),21)
        self.assertAlmostEqual(contrast_ratio((32,32,32),(32,32,32)),1)
        self.assertEqual(ideal_text_color((255,255,255)),(0,0,0))


class ExtractorTests(unittest.TestCase):
    def test_two_color_shares(self):
        a=np.zeros((20,40,3),dtype=np.uint8)
        a[:,:30]=[20,120,200]; a[:,30:]=[240,50,80]
        centers,weights=kmeans_colors(Image.fromarray(a),k=6)
        np.testing.assert_array_equal(centers,[[20,120,200],[240,50,80]])
        np.testing.assert_allclose(weights,[.75,.25])

    def test_one_pixel(self):
        c,w=kmeans_colors(Image.new('RGB',(1,1),(10,20,30)),k=12)
        np.testing.assert_array_equal(c,[[10,20,30]])
        np.testing.assert_allclose(w,[1])

    def test_thin_image(self):
        c,w=kmeans_colors(Image.new('RGB',(1,3000),'red'),k=6)
        np.testing.assert_array_equal(c,[[255,0,0]])
        np.testing.assert_allclose(w,[1])

    def test_seeded_repetition(self):
        image=Image.fromarray(np.random.default_rng(7).integers(0,256,(32,32,3),dtype=np.uint8))
        a,b=kmeans_colors(image,k=4,seed=42,sample=500)
        c,d=kmeans_colors(image,k=4,seed=42,sample=500)
        np.testing.assert_array_equal(a,c)
        np.testing.assert_allclose(b,d)
        self.assertAlmostEqual(float(b.sum()),1)

    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            kmeans_colors(Image.new('RGB',(2,2)),k=0)

if __name__ == '__main__':
    unittest.main()
