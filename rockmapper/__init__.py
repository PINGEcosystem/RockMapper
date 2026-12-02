"""RockMapper: Benthic habitat mapping from side-scan sonar mosaics."""

import os as _os

# Fix for PyTorch DLL conflicts on Windows (must be set before any torch imports)
# This applies when rockmapper is imported as a package, ensuring the fix works
# regardless of how the application is launched (conda, pip, direct python, etc.)
if _os.name == 'nt':  # Windows only
    _os.environ.setdefault('KMP_DUPLICATE_LIB_OK', 'TRUE')
    _os.environ.setdefault('OMP_NUM_THREADS', '1')

from .version import __version__

__all__ = ['__version__']
