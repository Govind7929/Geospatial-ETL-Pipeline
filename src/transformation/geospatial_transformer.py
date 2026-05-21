import pandas as pd


class GeospatialTransformer:
    """
    Transformation layer for cleaning and combining extracted data.
    """

    def __init__(self, logger):
        self.logger = logger

    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standard cleaning for all extracted datasets.
        """
        df = df.copy()
        df.columns = [col.strip().lower() for col in df.columns]

        if "districts" in df.columns:
            df = df.rename(columns={"districts": "district"})

        if "district" in df.columns:
            df["district"] = df["district"].astype(str).str.strip().str.title()

        if "year" in df.columns:
            df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")

        return df.drop_duplicates()

    def merge_metrics(
        self,
        ndvi_df: pd.DataFrame,
        lst_df: pd.DataFrame,
        rainfall_df: pd.DataFrame,
        water_df: pd.DataFrame,
        urban_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Merge all district-year metrics into one analytics-ready table.
        """
        self.logger.info("Merging all geospatial indicators.")

        dataframes = [
            self.clean_dataframe(ndvi_df),
            self.clean_dataframe(lst_df),
            self.clean_dataframe(rainfall_df),
            self.clean_dataframe(water_df),
            self.clean_dataframe(urban_df),
        ]

        final_df = dataframes[0]
        for metric_df in dataframes[1:]:
            final_df = final_df.merge(metric_df, on=["district", "year"], how="outer")

        final_df = final_df.sort_values(["district", "year"]).reset_index(drop=True)
        return final_df

    def add_change_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add year-over-year change metrics for numeric indicators.
        """
        self.logger.info("Adding year-over-year change metrics.")

        df = df.copy().sort_values(["district", "year"])
        metric_columns = [
            "ndvi_mean",
            "lst_mean_celsius",
            "rainfall_mm",
            "water_area_sq_km",
            "urban_area_sq_km",
        ]

        for column in metric_columns:
            if column in df.columns:
                df[f"{column}_yoy_change"] = df.groupby("district")[column].diff()

        return df.reset_index(drop=True)
