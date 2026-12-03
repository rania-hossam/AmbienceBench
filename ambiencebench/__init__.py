"""AmbienceBench: does a vision-language model change its answer when only the light changes?

Run any stage with ``python -m ambiencebench <command>``:

    preprocess   data/photos -> upright, sRGB, resized PNGs                (preprocess.py)
    augment      every photo under 12 lightings x 2 strengths + manifest   (augment.py, augmentations.py)
    evaluate     ask a model every question about every image              (evaluate.py)
    validate     check a response file: rows, errors, prompt tokens        (validate.py)
    analyze      metric tables with product-level confidence intervals     (analysis.py)
    website      data and image grids for the presentation website         (website.py)

``dataset.py`` reads the question sheet; ``config.py`` holds every path and model.
"""

__version__ = "1.1.0"
