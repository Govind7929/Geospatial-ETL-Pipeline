import json
import os

import pandas as pd


class DataLoader:
    """
    Loading/export layer.
    Saves raw, processed, and GeoJSON outputs to configured folders.
    """

    def __init__(self, config: dict, logger):
        self.config = config
        self.logger = logger
        paths = config["paths"]

        self.raw_path = paths["raw_data"]
        self.processed_path = paths["processed_data"]
        self.exports_path = paths["exports"]
        self.outputs = config.get("outputs", {})

    def save_dataframe(self, df: pd.DataFrame, file_name: str) -> None:
        """
        Save the final processed dataframe as CSV and/or Parquet.
        """
        os.makedirs(self.processed_path, exist_ok=True)

        if self.outputs.get("csv", True):
            csv_path = os.path.join(self.processed_path, f"{file_name}.csv")
            df.to_csv(csv_path, index=False)
            self.logger.info("CSV saved: %s", csv_path)

        if self.outputs.get("parquet", True):
            parquet_path = os.path.join(self.processed_path, f"{file_name}.parquet")
            df.to_parquet(parquet_path, index=False)
            self.logger.info("Parquet saved: %s", parquet_path)

    def save_raw_dataframe(self, df: pd.DataFrame, file_name: str) -> None:
        """
        Save a raw extracted dataframe as CSV.
        """
        os.makedirs(self.raw_path, exist_ok=True)

        output_path = os.path.join(self.raw_path, f"{file_name}.csv")
        df.to_csv(output_path, index=False)

        self.logger.info("Raw file saved: %s", output_path)

    def save_geojson(self, gee_feature_collection, file_name: str) -> None:
        """
        Save an Earth Engine FeatureCollection as GeoJSON.
        """
        if not self.outputs.get("geojson", True):
            return

        os.makedirs(self.exports_path, exist_ok=True)
        output_path = os.path.join(self.exports_path, f"{file_name}.geojson")

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(gee_feature_collection.getInfo(), file)

        self.logger.info("GeoJSON saved: %s", output_path)
