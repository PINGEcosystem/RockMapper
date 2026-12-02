'''Copyright (c) 2025 Cameron S. Bodine'''

#########
# Imports
import os, sys

# Set environment variable for PyTorch compatibility - this is needed for some workflows
# This must be set before any torch imports to avoid Windows DLL conflicts
try:
    # Only set if not already set - this ensures we don't override existing settings
    if 'KMP_DUPLICATE_LIB_OK' not in os.environ:
        os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
except Exception:
    # If we can't set it, continue anyway - this is a Windows-specific fix
    pass

# Debug
pingTilePath = os.path.normpath('../PINGTile')
pingTilePath = os.path.abspath(pingTilePath)
sys.path.insert(0, pingTilePath)
sys.path.insert(0, 'src')

from pingtile.model_preparation import prepare_mapper_model

pingSegPath = os.path.normpath('../PINGSeg')
pingSegPath = os.path.abspath(pingSegPath)
sys.path.insert(0, pingSegPath)
sys.path.insert(0, 'src')

# Set ROCKMAPPER utils dir
USER_DIR = os.path.expanduser('~')
GV_UTILS_DIR = os.path.join(USER_DIR, '.rockmapper')
if not os.path.exists(GV_UTILS_DIR):
    os.makedirs(GV_UTILS_DIR)

#=======================================================================
def do_work(
            inDir: str,
            outDirTop: str,
            modelDir: str,
            projName: str,
            mapRast: bool,
            mapShp: bool,
            epsg: int,
            windowSize_m: tuple,
            window_stride: int,
            minArea_percent: float,
            threadCnt: float, 
            mosaicFileType: str,
            predBatchSize: int,
            deleteIntData: bool=True,
            keepIndividualMaps: bool=False,
            minPatchSize: float=3,
            smoothShp: bool=False,
            smoothTol_m: float=0.5,
        ):

    prepare_mapper_model(modelDir, 'RockMapper')
    from rockmapper.utils import printUsage
    from pingtile.mapper_workflow import run_mapper_workflow

    def _predict_tiles_rock(imagesDF, modelDir, out_npz, predBatchSize, threadCnt, image_norm_method=None):
        # RockMapper now supports both TensorFlow and PyTorch backends
        # The default_predict_tiles function in mapper_workflow.py handles backend detection automatically
        try:
            from pingtile.mapper_workflow import default_predict_tiles
        except OSError as e:
            msg = str(e)
            if 'shm.dll' in msg or 'WinError 127' in msg:
                raise RuntimeError(
                    'PyTorch failed to load on Windows (shm.dll dependency issue). '
                    'This is usually caused by an incompatible torch/transformers combination. '
                    'Use a TensorFlow-compatible transformers version (e.g., 4.46.3) or reinstall a '
                    'CPU-only PyTorch build for your Python version, then restart Python and rerun RockMapper.'
                ) from e
            raise
        
        except ImportError as e:
            raise RuntimeError(
                'Failed to import pingtile segmentation dependencies. '
                'Install/repair pingtile, doodleverse_utils, tensorflow, tf-keras, and transformers.'
            ) from e
        
        try:
            return default_predict_tiles(
                imagesDF=imagesDF,
                modelDir=modelDir,
                out_npz=out_npz,
                predBatchSize=predBatchSize,
                threadCnt=threadCnt,
                image_norm_method=image_norm_method,
            )
        except ImportError as e:
            msg = str(e)
            if 'SegformerForSemanticSegmentation requires the PyTorch library' in msg or 'TFSegformerForSemanticSegmentation' in msg:
                raise RuntimeError(
                    'SegFormer dependencies are not available in this environment. '
                    'Use a TensorFlow-compatible transformers version (e.g., 4.46.3). '
                    'If you must use newer transformers, install a working CPU-only PyTorch build, '
                    'then restart Python and rerun RockMapper.'
                ) from e
            raise
    
    run_mapper_workflow(
        mapper_name='RockMapper',
        releases_repo='RockMapper',
        inDir=inDir,
        outDirTop=outDirTop,
        modelDir=modelDir,
        projName=projName,
        mapRast=mapRast,
        mapShp=mapShp,
        epsg=epsg,
        windowSize_m=windowSize_m,
        window_stride=window_stride,
        minArea_percent=minArea_percent,
        threadCnt=threadCnt,
        mosaicFileType=mosaicFileType,
        predBatchSize=predBatchSize,
        deleteIntData=deleteIntData,
        keepIndividualMaps=keepIndividualMaps,
        minPatchSize=minPatchSize,
        smoothShp=smoothShp,
        smoothTol_m=smoothTol_m,
        print_usage=printUsage,
        predict_tiles=_predict_tiles_rock,
    )

    return