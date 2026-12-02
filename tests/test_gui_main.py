import json
import os
import tempfile
import unittest
from unittest import mock

from rockmapper import gui_main


class DefaultsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = os.path.join(self.temp.name, 'settings', 'user_params.json')

    def test_round_trip_all_form_values(self):
        values = dict(gui_main.DEFAULTS, inDir='my mosaics', epsg='12345',
                      mapRast=False, keepIndividualMaps=True, extra_event='ignored')
        gui_main._save_defaults(self.path, values)
        loaded = gui_main._load_defaults(self.path)
        self.assertEqual(loaded, {key: values[key] for key in gui_main.DEFAULTS})
        self.assertNotIn('extra_event', loaded)

    def test_missing_and_partial_defaults(self):
        self.assertEqual(gui_main._load_defaults(self.path), gui_main.DEFAULTS)
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, 'w', encoding='utf-8') as file:
            json.dump({'projName': 'saved', 'unknown': True}, file)
        loaded = gui_main._load_defaults(self.path)
        self.assertEqual(loaded['projName'], 'saved')
        self.assertEqual(loaded['epsg'], gui_main.DEFAULTS['epsg'])
        self.assertNotIn('unknown', loaded)

    def test_invalid_defaults_raise_error(self):
        os.makedirs(os.path.dirname(self.path))
        for content in ('{', '[]', '{"mapRast": "false"}',
                        '{"seg_model": "unsupported"}'):
            with self.subTest(content=content):
                with open(self.path, 'w', encoding='utf-8') as file:
                    file.write(content)
                with self.assertRaises(ValueError):
                    gui_main._load_defaults(self.path)

    def test_failed_save_preserves_previous_defaults(self):
        gui_main._save_defaults(self.path, gui_main.DEFAULTS)
        with mock.patch.object(gui_main.os, 'replace', side_effect=OSError('disk error')):
            with self.assertRaisesRegex(OSError, 'disk error'):
                gui_main._save_defaults(self.path, dict(gui_main.DEFAULTS, projName='new'))
        self.assertEqual(gui_main._load_defaults(self.path), gui_main.DEFAULTS)
        self.assertEqual(os.listdir(os.path.dirname(self.path)), ['user_params.json'])


class ParametersTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.input_dir = os.path.join(self.temp.name, 'input')
        self.output_dir = os.path.join(self.temp.name, 'output')
        os.mkdir(self.input_dir)
        os.mkdir(self.output_dir)
        with open(os.path.join(self.input_dir, 'mosaic.tif'), 'wb'):
            pass
        self.values = dict(gui_main.DEFAULTS, inDir=self.input_dir,
                           outDirTop=self.output_dir, projName='test')

    def test_parameters_match_processing_api(self):
        params = gui_main._parameters(self.values)
        self.assertEqual(params['windowSize_m'], (24, 24))
        self.assertEqual(params['predBatchSize'], 10)
        self.assertEqual(params['modelDir'], os.path.join(
            gui_main.UTILS_DIR, 'models', self.values['seg_model']))
        self.assertTrue(params['mapRast'])
        self.assertFalse(params['keepIndividualMaps'])
        self.assertIsInstance(gui_main._parameters(
            dict(self.values, threadCnt='-1'))['threadCnt'], int)

    def test_rejects_unsafe_project_paths(self):
        for name in ('..', '../input', 'a\\b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                gui_main._parameters(dict(self.values, projName=name))
        with self.assertRaisesRegex(ValueError, 'must not contain'):
            gui_main._parameters(dict(self.values, outDirTop=self.temp.name, projName='input'))
        with self.assertRaisesRegex(ValueError, 'must not contain'):
            gui_main._parameters(dict(self.values, outDirTop=self.input_dir))

    def test_requires_existing_matching_mosaics_and_output(self):
        with self.assertRaisesRegex(ValueError, 'No mosaics'):
            gui_main._parameters(dict(self.values, mosaicFileType='.png'))
        with self.assertRaisesRegex(ValueError, 'at least one output'):
            gui_main._parameters(dict(self.values, mapRast=False, mapShp=False))
        os.mkdir(os.path.join(self.input_dir, 'directory.png'))
        with self.assertRaisesRegex(ValueError, 'No mosaics'):
            gui_main._parameters(dict(self.values, mosaicFileType='.png'))

    def test_rejects_invalid_numerical_values(self):
        for key, value in (('epsg', '0'), ('window_stride', '0'),
                           ('minArea_percent', '1.1'), ('smoothTol_m', 'nan'),
                           ('threadCnt', '-0.5'), ('predBatchSize', '2.5')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gui_main._parameters(dict(self.values, **{key: value}))
        with mock.patch.object(gui_main.os, 'cpu_count', return_value=2):
            with self.assertRaisesRegex(ValueError, 'too small'):
                gui_main._parameters(dict(self.values, threadCnt='0.1'))

    def test_processing_reports_success_and_failure(self):
        window = mock.Mock()
        params = self.values.copy()
        module = mock.Mock()
        with mock.patch.dict('sys.modules', {'rockmapper.rock_mapper': module}):
            gui_main._run_processing(window, params)
            module.do_work.assert_called_once_with(**params)
            window.write_event_value.assert_called_with('-FINISHED-', None)
            module.do_work.side_effect = RuntimeError('processing failed')
            gui_main._run_processing(window, params)
            window.write_event_value.assert_called_with('-FINISHED-', 'processing failed')


if __name__ == '__main__':
    unittest.main()
