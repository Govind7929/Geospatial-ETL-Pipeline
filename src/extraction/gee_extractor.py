import ee
import pandas as pd


class GEEExtractor:
    """
    Extraction layer for Google Earth Engine datasets.
    """

    DEFAULT_SCALES = {
        "ndvi": 250,
        "lst": 1000,
        "rainfall": 5566,
        "water": 30,
        "urban": 500,
    }

    def __init__(self, config: dict, logger):
        self.config = config
        self.logger = logger
        gee_config = config["gee"]

        self.country = gee_config["country"]
        self.state = gee_config["state"]
        self.start_year = int(gee_config["start_year"])
        self.end_year = int(gee_config["end_year"])
        self.tile_scale = int(config.get("processing", {}).get("tile_scale", 4))
        self.scales = {**self.DEFAULT_SCALES, **config.get("scales", {})}

        if self.start_year > self.end_year:
            raise ValueError("gee.start_year must be less than or equal to gee.end_year")

    def get_maharashtra_districts(self):
        """
        Extract Maharashtra district boundaries using the FAO GAUL level 2 dataset.
        """
        self.logger.info("Extracting Maharashtra district boundaries.")

        dataset_id = self.config["datasets"]["districts"]
        return (
            ee.FeatureCollection(dataset_id)
            .filter(ee.Filter.eq("ADM0_NAME", self.country))
            .filter(ee.Filter.eq("ADM1_NAME", self.state))
        )

    def extract_district_metadata(self, districts) -> pd.DataFrame:
        """
        Convert district FeatureCollection metadata into a local dataframe.
        """
        self.logger.info("Extracting district metadata.")

        district_list = districts.aggregate_array("ADM2_NAME").getInfo()
        records = [
            {
                "district": district,
                "state": self.state,
                "country": self.country,
            }
            for district in district_list
        ]
        return pd.DataFrame(records)

    def calculate_ndvi(self, districts) -> pd.DataFrame:
        """
        Calculate annual mean NDVI for each district.
        Dataset: MODIS/061/MOD13Q1
        """
        self.logger.info("Extracting NDVI data.")

        records = []
        for year in self._years():
            image = (
                ee.ImageCollection(self.config["datasets"]["ndvi"])
                .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
                .select("NDVI")
                .mean()
                .multiply(0.0001)
                .rename("ndvi")
            )
            records.extend(
                self._reduce_image_by_district(
                    image=image,
                    districts=districts,
                    year=year,
                    reducer=ee.Reducer.mean(),
                    scale=self.scales["ndvi"],
                    reducer_property="mean",
                    output_column="ndvi_mean",
                )
            )

        return pd.DataFrame(records)

    def calculate_lst(self, districts) -> pd.DataFrame:
        """
        Calculate annual mean daytime land surface temperature in Celsius.
        Dataset: MODIS/061/MOD11A2
        """
        self.logger.info("Extracting LST data.")

        records = []
        for year in self._years():
            image = (
                ee.ImageCollection(self.config["datasets"]["lst"])
                .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
                .select("LST_Day_1km")
                .mean()
                .multiply(0.02)
                .subtract(273.15)
                .rename("lst_celsius")
            )
            records.extend(
                self._reduce_image_by_district(
                    image=image,
                    districts=districts,
                    year=year,
                    reducer=ee.Reducer.mean(),
                    scale=self.scales["lst"],
                    reducer_property="mean",
                    output_column="lst_mean_celsius",
                )
            )

        return pd.DataFrame(records)

    def calculate_rainfall(self, districts) -> pd.DataFrame:
        """
        Calculate mean annual total rainfall for each district.
        Dataset: UCSB-CHG/CHIRPS/DAILY
        """
        self.logger.info("Extracting rainfall data.")

        records = []
        for year in self._years():
            image = (
                ee.ImageCollection(self.config["datasets"]["rainfall"])
                .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
                .select("precipitation")
                .sum()
                .rename("rainfall_mm")
            )
            records.extend(
                self._reduce_image_by_district(
                    image=image,
                    districts=districts,
                    year=year,
                    reducer=ee.Reducer.mean(),
                    scale=self.scales["rainfall"],
                    reducer_property="mean",
                    output_column="rainfall_mm",
                )
            )

        return pd.DataFrame(records)

    def calculate_water_body_area(self, districts) -> pd.DataFrame:
        """
        Calculate seasonal or permanent water area in square kilometers.
        Dataset: JRC/GSW1_4/YearlyHistory
        """
        self.logger.info("Extracting water body data.")

        records = []
        for year in self._years():
            image = (
                ee.ImageCollection(self.config["datasets"]["water"])
                .filter(ee.Filter.eq("year", year))
                .first()
            )
            water_mask = ee.Image(image).select("waterClass").gte(2).selfMask()
            water_area = (
                water_mask.multiply(ee.Image.pixelArea())
                .divide(1_000_000)
                .rename("water_area_sq_km")
            )
            records.extend(
                self._reduce_image_by_district(
                    image=water_area,
                    districts=districts,
                    year=year,
                    reducer=ee.Reducer.sum(),
                    scale=self.scales["water"],
                    reducer_property="sum",
                    output_column="water_area_sq_km",
                )
            )

        return pd.DataFrame(records)

    def calculate_urban_area(self, districts) -> pd.DataFrame:
        """
        Calculate urban and built-up area in square kilometers.
        Dataset: MODIS/061/MCD12Q1, IGBP class 13.
        """
        self.logger.info("Extracting urban expansion data.")

        records = []
        for year in self._years():
            image = (
                ee.ImageCollection(self.config["datasets"]["landcover"])
                .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
                .first()
            )
            urban_mask = ee.Image(image).select("LC_Type1").eq(13).selfMask()
            urban_area = (
                urban_mask.multiply(ee.Image.pixelArea())
                .divide(1_000_000)
                .rename("urban_area_sq_km")
            )
            records.extend(
                self._reduce_image_by_district(
                    image=urban_area,
                    districts=districts,
                    year=year,
                    reducer=ee.Reducer.sum(),
                    scale=self.scales["urban"],
                    reducer_property="sum",
                    output_column="urban_area_sq_km",
                )
            )

        return pd.DataFrame(records)

    def _years(self):
        return range(self.start_year, self.end_year + 1)

    def _reduce_image_by_district(
        self,
        image,
        districts,
        year: int,
        reducer,
        scale: int,
        reducer_property: str,
        output_column: str,
    ) -> list[dict]:
        stats = image.reduceRegions(
            collection=districts,
            reducer=reducer,
            scale=scale,
            tileScale=self.tile_scale,
        ).getInfo()

        records = []
        for feature in stats.get("features", []):
            properties = feature.get("properties", {})
            records.append(
                {
                    "year": year,
                    "district": properties.get("ADM2_NAME"),
                    output_column: properties.get(reducer_property),
                }
            )

        self.logger.info(
            "Extracted %s records for %s %s.",
            len(records),
            output_column,
            year,
        )
        return records
