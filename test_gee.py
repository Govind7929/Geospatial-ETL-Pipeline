"""
Manual Google Earth Engine smoke check.

Run:
    python test_gee.py
"""

import ee


def main() -> None:
    ee.Initialize()

    dataset = ee.ImageCollection("MODIS/061/MOD13Q1")
    first_image = dataset.first()

    print("Total Images:", dataset.size().getInfo())
    print("First Image ID:", first_image.id().getInfo())


if __name__ == "__main__":
    main()
