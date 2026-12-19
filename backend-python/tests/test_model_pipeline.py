import unittest

import numpy as np

from src.preprocessing import extract_beats, label_beats_with_annotations
from src.training import FEATURE_COLUMNS, beat_to_features, group_train_test_indices


class AnnotationMatchingTests(unittest.TestCase):
    def test_only_matches_nearby_annotation_once(self):
        beats = [
            {"r_peak": 100},
            {"r_peak": 110},
            {"r_peak": 500},
        ]
        annotation = type(
            "Annotation",
            (),
            {"sample": np.array([105, 500]), "symbol": ["V", "N"]},
        )()

        label_beats_with_annotations(beats, annotation, fs=360)

        self.assertEqual(beats[0].get("annotation"), "V")
        self.assertNotIn("annotation", beats[1])
        self.assertEqual(beats[2].get("annotation"), "N")

    def test_does_not_match_annotation_outside_tolerance(self):
        beats = [{"r_peak": 100}]
        annotation = type(
            "Annotation",
            (),
            {"sample": np.array([160]), "symbol": ["V"]},
        )()

        label_beats_with_annotations(beats, annotation, fs=360)

        self.assertNotIn("annotation", beats[0])


class RecordIndependentSplitTests(unittest.TestCase):
    def test_train_and_test_records_do_not_overlap(self):
        labels = np.tile([0, 1], 40)
        groups = np.repeat([f"record-{i}" for i in range(8)], 10)

        train_indices, test_indices = group_train_test_indices(
            labels,
            groups,
            test_size=0.25,
            random_state=7,
        )

        self.assertFalse(set(groups[train_indices]) & set(groups[test_indices]))
        self.assertEqual(set(labels[train_indices]), {0, 1})
        self.assertEqual(set(labels[test_indices]), {0, 1})


class MorphologyFeatureTests(unittest.TestCase):
    def test_waveform_shape_is_included_in_model_features(self):
        morphology = np.linspace(-1, 1, 32)
        features = beat_to_features({"morphology": morphology})

        self.assertEqual(len(FEATURE_COLUMNS), 40)
        self.assertEqual(
            [features[f"morphology_{i}"] for i in range(32)],
            morphology.tolist(),
        )

    def test_extracted_morphology_has_fixed_finite_shape_at_signal_edges(self):
        signal = np.sin(np.linspace(0, 20 * np.pi, 3600))
        beats = extract_beats(signal, fs=360, peaks=[0, 1800, 3599])

        for beat in beats:
            self.assertEqual(len(beat["morphology"]), 32)
            self.assertTrue(np.isfinite(beat["morphology"]).all())


if __name__ == "__main__":
    unittest.main()
