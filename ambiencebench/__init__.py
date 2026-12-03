"""AmbienceBench: does a vision-language model change its answer when only the light changes?

The package is the whole pipeline, one module per stage:

    config     where everything lives on disk
    sheet      reading the team's question sheet (products, photos, questions)
    prepare    step 4: upright, sRGB, resized PNGs with no metadata
    lighting   the 12 lighting changes and their settings (pure functions)
    render     step 5: every lighting version of every photo, plus a manifest
    ask        steps 7-9: send each image and question to a vLLM server
    analyse    step 10: change rates, noise, accuracy, with product-level bootstrap
    site       data and image sheets for the presentation website
"""

__version__ = "1.0.0"
