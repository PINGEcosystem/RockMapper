'''RockMapper's graphical processing interface.'''

import glob
import json
import math
import os
import tempfile
import threading
import time
import traceback
import webbrowser
from datetime import timedelta


MODEL_NAMES = (
    # 'RockMapper_20250628_v1',
    # 'RockMapper_20251117_v2',
    # 'RockMapper_20261201_v3',
    'RockMapper_20261201_v3.0.1',
)
UTILS_DIR = os.path.join(os.path.expanduser('~'), '.rockmapper')
USER_DEFAULTS = os.path.join(UTILS_DIR, 'user_params.json')

# Preserve the current development settings as editable initial values.
DEFAULTS = {
    'seg_model': 'RockMapper_20261201_v3.0.1',
    'inDir': r'Z:\scratch\rockmapper\mosaics',
    'mosaicFileType': '.tif',
    'outDirTop': r'Z:\scratch\rockmapper\test_20261202',
    'projName': 'rockmapper_v3_test',
    'mapRast': True,
    'mapShp': True,
    'mapProb': False,
    'shpStats': False,
    'epsg': '32615',
    'window_width': '24',
    'window_height': '24',
    'window_stride': '6',
    'minArea_percent': '0.75',
    'threadCnt': '0.75',
    'predBatchSize': '30',
    'minPatchSize': '5',
    'smoothShp': True,
    'smoothTol_m': '0.3',
    'deleteIntData': True,
    'keepIndividualMaps': False,
}


def _load_defaults(path):
    defaults = DEFAULTS.copy()
    try:
        with open(path, encoding='utf-8') as file:
            saved = json.load(file)
    except FileNotFoundError:
        return defaults
    if not isinstance(saved, dict):
        raise ValueError('Saved defaults must be a JSON object.')
    for key, default in DEFAULTS.items():
        if key in saved:
            if not isinstance(saved[key], type(default)):
                raise ValueError('Invalid saved value for {}.'.format(key))
            defaults[key] = saved[key]
    if defaults['seg_model'] not in MODEL_NAMES:
        raise ValueError('The saved segmentation model is not supported.')
    return defaults


def _save_defaults(path, values):
    saved = {key: values[key] for key in DEFAULTS}
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory,
                                         delete=False) as file:
            temp_path = file.name
            json.dump(saved, file, indent=2)
            file.write('\n')
        os.replace(temp_path, path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def _overlaps(path_a, path_b):
    """Return whether either resolved path contains the other."""
    path_a = os.path.normcase(os.path.realpath(path_a))
    path_b = os.path.normcase(os.path.realpath(path_b))
    try:
        common = os.path.commonpath((path_a, path_b))
    except ValueError:
        return False
    return common in (path_a, path_b)


def _parameters(values):
    """Validate form values and produce arguments for do_work."""
    in_dir = os.path.abspath(os.path.expanduser(values['inDir'].strip()))
    out_dir = os.path.abspath(os.path.expanduser(values['outDirTop'].strip()))
    if not values['inDir'].strip() or not os.path.isdir(in_dir):
        raise ValueError('Choose an existing input mosaic folder.')
    if not values['outDirTop'].strip() or not os.path.isdir(out_dir):
        raise ValueError('Choose an existing output folder.')

    name = values['projName'].strip()
    if (not name or name in ('.', '..') or name.endswith(('.', ' '))
            or any(c in name for c in '<>:"/\\|?*')
            or any(ord(c) < 32 for c in name)):
        raise ValueError('Enter a valid project folder name, without path separators.')

    project_dir = os.path.join(out_dir, name)
    if os.path.islink(project_dir):
        raise ValueError('The project folder must not be a symbolic link.')
    if os.path.exists(project_dir) and not os.path.isdir(project_dir):
        raise ValueError('The project path already exists and is not a folder.')
    if _overlaps(in_dir, project_dir):
        raise ValueError('The input and project folders must not contain one another.')

    model = values['seg_model']
    if model not in MODEL_NAMES:
        raise ValueError('Select a supported segmentation model.')
    model_dir = os.path.join(UTILS_DIR, 'models', model)
    if _overlaps(project_dir, model_dir):
        raise ValueError('The project folder must not overlap the model folder.')

    extension = values['mosaicFileType'].strip()
    if not extension.startswith('.') or len(extension) < 2 or not extension[1:].isalnum():
        raise ValueError('Enter a file extension such as .tif.')
    if not any(os.path.isfile(path) for path in
               glob.iglob(os.path.join(in_dir, '**', '*' + extension), recursive=True)):
        raise ValueError('No mosaics matching *{} were found in the input folder.'.format(extension))
    if not values['mapRast'] and not values['mapShp'] and not values['mapProb']:
        raise ValueError('Select at least one output: raster, shapefile or class probability rasters.')
    if values['shpStats'] and not values['mapShp']:
        raise ValueError('Patch probability statistics require the shapefile export.')

    def integer(key, label):
        try:
            number = int(values[key])
        except (TypeError, ValueError):
            raise ValueError('{} must be a positive whole number.'.format(label)) from None
        if number <= 0:
            raise ValueError('{} must be a positive whole number.'.format(label))
        return number

    def number(key, label, minimum=0, maximum=None):
        try:
            result = float(values[key])
        except (TypeError, ValueError):
            raise ValueError('{} must be a number.'.format(label)) from None
        if not math.isfinite(result) or result < minimum or (maximum is not None and result > maximum):
            raise ValueError('{} must be between {} and {}.'.format(label, minimum, maximum)
                             if maximum is not None else
                             '{} must be at least {}.'.format(label, minimum))
        return result

    width = integer('window_width', 'Window width')
    height = integer('window_height', 'Window height')
    thread_count = number('threadCnt', 'Thread count', minimum=-(os.cpu_count() or 1))
    if (thread_count < 0 or thread_count >= 1) and not thread_count.is_integer():
        raise ValueError('Thread count must be a whole number when negative or at least 1.')
    if 0 < thread_count < 1 and int((os.cpu_count() or 1) * thread_count) == 0:
        raise ValueError('Thread fraction is too small to select a CPU; use 1 instead.')
    if thread_count < 0 or thread_count >= 1:
        thread_count = int(thread_count)
    return {
        'inDir': in_dir,
        'outDirTop': out_dir,
        'projName': name,
        'modelDir': model_dir,
        'mosaicFileType': extension,
        'mapRast': values['mapRast'],
        'mapShp': values['mapShp'],
        'mapProb': values['mapProb'],
        'shpStats': values['shpStats'],
        'epsg': integer('epsg', 'EPSG code'),
        'windowSize_m': (width, height),
        'window_stride': integer('window_stride', 'Window stride'),
        'minArea_percent': number('minArea_percent', 'Minimum valid area', maximum=1),
        'threadCnt': thread_count,
        'predBatchSize': integer('predBatchSize', 'Prediction batch size'),
        'minPatchSize': number('minPatchSize', 'Minimum patch size'),
        'smoothShp': values['smoothShp'],
        'smoothTol_m': number('smoothTol_m', 'Smoothing tolerance'),
        'deleteIntData': values['deleteIntData'],
        'keepIndividualMaps': values['keepIndividualMaps'],
    }


def _run_processing(window, params):
    started = time.monotonic()
    try:
        from rockmapper.rock_mapper import do_work
        print('\nMapping habitat with RockMapper...\n', flush=True)
        do_work(**params)
        print('\nTotal processing time: {}'.format(
            timedelta(seconds=round(time.monotonic() - started))), flush=True)
    except (Exception, SystemExit) as exc:
        traceback.print_exc()
        window.write_event_value('-FINISHED-', str(exc) or repr(exc))
    else:
        window.write_event_value('-FINISHED-', None)


def gui():
    import FreeSimpleGUI as sg

    sg.set_options(tooltip_time=500, tooltip_offset=(18, 18))
    try:
        defaults = _load_defaults(USER_DEFAULTS)
    except (OSError, ValueError) as exc:
        sg.popup_error('Could not load saved defaults from {}:\n{}\n\n'
                       'Built-in defaults will be used.'.format(USER_DEFAULTS, exc),
                       title='RockMapper')
        defaults = DEFAULTS.copy()

    def field(label, key, tip, size=(12, 1)):
        return [sg.Text(label, size=(29, 1)),
                sg.Input(default_text=defaults[key], key=key, size=size, tooltip=tip)]

    heading = ('Helvetica', 14, 'underline')
    logo = os.path.join(os.path.dirname(__file__), 'logo.png')
    layout = [
        [sg.Image(filename=logo, subsample=4),
         sg.Text('RockMapper', font=('Helvetica', 24, 'bold'))],
        [sg.Text('Help and Documentation', font=heading)],
        [sg.Button('Using RockMapper', key='-HELP-'),
         sg.Button('Report an Issue', key='-ISSUE-')],
        [sg.HorizontalSeparator()],
        [sg.Text('Input and Output', font=heading)],
        [sg.Text('Folder containing sonar mosaics (including subfolders)')],
        [sg.Input(defaults['inDir'], key='inDir', size=(65, 1)),
         sg.FolderBrowse(target='inDir')],
        [sg.Text('Output folder')],
        [sg.Input(defaults['outDirTop'], key='outDirTop', size=(65, 1)),
         sg.FolderBrowse(target='outDirTop')],
        field('Project name', 'projName', 'A project folder will be created inside the output folder.', (40, 1)),
        field('Mosaic file extension', 'mosaicFileType', 'File extension to search for recursively, e.g. .tif.'),
        [sg.Text('Segmentation model', size=(29, 1)),
         sg.Combo(MODEL_NAMES, default_value=defaults['seg_model'], key='seg_model',
                  readonly=True, size=(30, 1), tooltip='Models are downloaded automatically if needed.')],
        [sg.Checkbox('Export raster', default=defaults['mapRast'], key='mapRast'),
         sg.Checkbox('Export shapefile', default=defaults['mapShp'], key='mapShp')],
        [sg.Checkbox('Export class probability rasters', default=defaults['mapProb'], key='mapProb',
                     tooltip='One raster of probabilities (0-1) for each class.'),
         sg.Checkbox('Add class probability stats to shapefile', default=defaults['shpStats'], key='shpStats',
                     tooltip='Average, standard deviation, median, min and max of each class for every patch.')],
        [sg.Checkbox('Keep individual maps for each mosaic', default=defaults['keepIndividualMaps'],
                     key='keepIndividualMaps',
                     tooltip='Process each source mosaic separately rather than combining them.')],
        [sg.HorizontalSeparator()],
        [sg.Text('Processing Parameters', font=heading)],
        field('Output EPSG code', 'epsg', 'Use a projected coordinate system with metre units.'),
        field('Window width [m]', 'window_width', 'Width of the moving prediction window in metres.'),
        field('Window height [m]', 'window_height', 'Height of the moving prediction window in metres.'),
        field('Window stride [m]', 'window_stride', 'Distance between successive prediction windows.'),
        field('Minimum valid area [0-1]', 'minArea_percent', 'Minimum fraction of a window containing valid data.'),
        field('Thread count', 'threadCnt', '0 = all; a fraction uses that proportion; negative leaves CPUs free.'),
        field('Prediction batch size', 'predBatchSize', 'Number of tiles predicted in each batch.'),
        [sg.HorizontalSeparator()],
        [sg.Text('Shapefile and Intermediate Data', font=heading)],
        field('Minimum patch size [m²]', 'minPatchSize', 'Minimum polygon area to retain.'),
        [sg.Checkbox('Smooth shapefile polygons', default=defaults['smoothShp'], key='smoothShp')],
        field('Smoothing tolerance [m]', 'smoothTol_m', 'Higher values produce more smoothing.'),
        [sg.Checkbox('Delete intermediate data', default=defaults['deleteIntData'], key='deleteIntData')],
    ]
    window = sg.Window(
        'RockMapper', [[sg.Column(layout, scrollable=True, vertical_scroll_only=True,
                                  size=(800, 600), expand_x=True, expand_y=True)],
                       [sg.Text('Ready', key='-STATUS-', expand_x=True)],
                       [sg.Button('Run', key='-RUN-'), sg.Button('Save Defaults'), sg.Button('Quit')]],
        resizable=True, finalize=True, enable_close_attempted_event=True)
    running = False
    while True:
        event, values = window.read()
        if event in (sg.WIN_CLOSED, sg.WINDOW_CLOSE_ATTEMPTED_EVENT, 'Quit'):
            if running:
                sg.popup('Processing is still running. Wait for it to finish before closing.',
                         title='RockMapper')
                continue
            break
        if event == '-HELP-':
            webbrowser.open('https://github.com/PINGEcosystem/RockMapper#usage')
        elif event == '-ISSUE-':
            webbrowser.open('https://github.com/PINGEcosystem/RockMapper/issues')
        elif event == 'Save Defaults':
            try:
                _save_defaults(USER_DEFAULTS, values)
            except (OSError, ValueError) as exc:
                sg.popup_error('Could not save defaults to {}:\n{}'.format(USER_DEFAULTS, exc),
                               title='RockMapper')
            else:
                sg.popup('Defaults saved to {}.'.format(USER_DEFAULTS), title='RockMapper')
        elif event == '-RUN-':
            try:
                params = _parameters(values)
            except ValueError as exc:
                sg.popup_error(str(exc), title='Invalid parameters', background_color='light red')
                continue
            project = os.path.join(params['outDirTop'], params['projName'])
            if os.path.exists(project):
                answer = sg.popup_yes_no(
                    'The existing project folder and ALL of its contents will be deleted:\n\n'
                    '{}\n\nContinue?'.format(project), title='Confirm overwrite', background_color='#F5EC00', text_color='black')
                if answer != 'Yes':
                    continue
            running = True
            window['-RUN-'].update(disabled=True)
            window['-STATUS-'].update('Processing... See the launching terminal for progress.')
            # Hide window
            window.minimize()
            threading.Thread(target=_run_processing, args=(window, params), daemon=False).start()
        elif event == '-FINISHED-':
            # Reopen window and update status
            window.normal()
            running = False
            window['-RUN-'].update(disabled=False)
            if values[event] is not None:
                window['-STATUS-'].update('Processing failed. See the terminal for details.')
                sg.popup_error('Processing failed:\n{}'.format(values[event]), title='RockMapper', background_color="#BA271D", text_color='white')
            else:
                window['-STATUS-'].update('Processing complete.')
                sg.popup('Processing complete.', title='RockMapper', background_color="#2F9243", text_color='white')
    window.close()


if __name__ == '__main__':
    gui()
