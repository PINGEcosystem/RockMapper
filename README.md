# <img width="100" height="100" alt="RockMapper logo" src="https://github.com/user-attachments/assets/b79cfeb7-396e-42ae-9867-8abff79679f2" /> RockMapper

[![PyPI - Version](https://img.shields.io/pypi/v/rockmapper?style=flat-square&label=Latest%20Version%20(PyPi))](https://pypi.org/project/rockmapper/)
[![GitHub last commit](https://img.shields.io/github/last-commit/PINGEcosystem/RockMapper)](https://github.com/PINGEcosystem/RockMapper/commits)
[![GitHub commit activity](https://img.shields.io/github/commit-activity/m/PINGEcosystem/RockMapper)](https://github.com/PINGEcosystem/RockMapper/commits)
[![GitHub](https://img.shields.io/github/license/PINGEcosystem/RockMapper)](https://github.com/PINGEcosystem/RockMapper/blob/main/LICENSE)

Interface for predicting and mapping benthic habitat (substrates) from any side-scan sonar mosaic.

## Overview

`RockMapper` is an open-source Python interface for automatically predicting and mapping rock from any side-scan sonar mosaic(s). `RockMapper` leverages fine-tuned [SegFormer](https://github.com/NVlabs/SegFormer) pre-trained models to automatically classify "rocky" substrate- defined as any hard particle greater than 2 mm in size. `RockMapper` uses the Udden-Wentworth grain size scale when classifying substrate into four classes: other (fines <2mm), gravel (2mm - 64mm), boulder/cobble (>64mm ), and bedrock (unfractured hard substrates) (Wentworth 1922).

## Published Documentation

### Journal Article

Wolfenkoehler, W. A., Bodine, C. S., & Long, J. M. (forthcoming). Evaluating `RockMapper`: A software to automatically map aquatic substrate from sonar images.

<!-- In this study `RockMapper` was evaluated by comparing output maps to those made by manual methods, allowing future substrate delineators to better understand the potential strengths or limitations of each approach. `RockMapper` mapping resulted in similar accuracy to manual methods, which ranged between 61-98%, while also saving ~ 11 minutes per hectare of manual delineation time. Additionally, `RockMapper` appeared to generalize well to new rivers, indicating reproducibility to unseen datasets. -->

*Accuracy and performance details forthcoming.*

### Model Training Data (georeferenced)

Wolfenkoehler, W., and Long, J., 2026, Substrate classifications of three rivers in eastern Oklahoma: U.S. Geological Survey data release, https://doi.org/10.5066/P1CZGXSF

### AI-Compliant Dataset
*Forthcoming*

## Installation

1. Install [Miniforge](https://conda-forge.org/download/). Additional information available on the [PINGMapper Website](https://cameronbodine.github.io/PINGMapper/docs/gettingstarted/Installation.html#step-1---install-miniforge).
2. Open the Miniforge prompt. [More Info](https://cameronbodine.github.io/PINGMapper/docs/gettingstarted/Installation.html#step-2---open-miniforge-prompt)
3. Install `PINGInstaller` with the following command:
    ```
    pip install --no-cache-dir -U pinginstaller
    ```
4. Install `RockMapper` with the following command:
    ```
    python -m pinginstaller rockmapper
    ```

## Usage

1. Launch RockMapper: RockMapper can be launched in several ways.
    
    a. PINGWizard via Desktop Shorcut **[Recommended]** - Double click `PINGWizard.bat` on your desktop (or where you saved it).

    b. PINGWizard via Miniforge prompt *[Recommended second]*:
    ```
    conda run -n pingwizard python -m pingwizard
    ````

    Then select RockMapper from the Utility drop down and click `RockMapper` button.

    OR

    c. Bypass PINGWizard *[Recommended last]*:
    ```
    conda run -n rockmapper_torch python -m rockmapper
    ```

2. Choose the folder containing the input mosaics and an existing output folder. Mosaics matching the specified extension are found recursively.
3. Enter a project name, choose a model and output formats, and adjust the processing parameters. The EPSG code should identify a projected coordinate system in metres. Models are downloaded automatically if needed.
4. Optionally click **Save Defaults** to reuse the current settings the next time you open RockMapper. The settings are stored in `~/.rockmapper/user_params.json`; saving does not start processing or validate the input files.
5. Click **Run**. Progress and detailed errors are printed in the launching terminal. The window reports completion or failure.

The processing workflow **deletes an existing project folder and all of its contents** before starting. The GUI asks for confirmation first; choose a different project name to keep an existing project. Input and project folders must not contain one another.

Before saving your own defaults, the initial folder paths and processing parameters reflect the current development configuration; change them for your data before running. If saved defaults cannot be loaded, RockMapper reports the error and uses the built-in defaults.

The GPU environment is named `rockmapper_torch_gpu`. Older GPU configuration
files named it `carpscouter-gpu`; the installer creates the corrected environment
instead of changing or deleting that older environment.
The GPU environment pins the PyTorch CUDA 12.6 wheels: the CUDA 13 build was
observed to crash during GPU initialization in WSL. Both pip indexes apply to
all pip requirements, so the CUDA index alone does not prevent pip from selecting
a newer PyTorch build from PyPI.
