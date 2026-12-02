'''
Copyright (c) 2025 Cameron S. Bodine
'''

#########
# Imports
import os, sys

# Fix for PyTorch DLL conflicts on Windows - set before any imports
# This MUST be set before torch is imported, even lazily
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

# Also set OMP_NUM_THREADS to avoid OpenMP conflicts
os.environ.setdefault('OMP_NUM_THREADS', '1')

# Add 'rockmapper' to the path, may not need after pypi package...
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PACKAGE_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.append(PACKAGE_DIR)

# Debug
pingTilePath = os.path.normpath('../PINGTile')
pingTilePath = os.path.abspath(pingTilePath)
sys.path.insert(0, pingTilePath)
sys.path.insert(0, 'src')

pingSegPath = os.path.normpath('../PINGSeg')
pingSegPath = os.path.abspath(pingSegPath)
sys.path.insert(0, pingSegPath)
sys.path.insert(0, 'src')

# Set GHOSTVISION utils dir
USER_DIR = os.path.expanduser('~')
GV_UTILS_DIR = os.path.join(USER_DIR, '.rockmapper')
if not os.path.exists(GV_UTILS_DIR):
    os.makedirs(GV_UTILS_DIR)

# Default function to run
if len(sys.argv) == 1:
    to_do = 'gui'
else:
    to_do = sys.argv[1]

#=======================================================================
def main(process):
    '''
    '''

    from rockmapper.version import __version__
    print("\n\nRockMapper v{}".format(__version__))

    # Launch GUI
    if process == 'gui':
        print('\n\nLaunching RockMapper gui...\n\n')

        from rockmapper.gui_main import gui
        gui()

    return

#=======================================================================
if __name__ == "__main__":
    main(to_do)