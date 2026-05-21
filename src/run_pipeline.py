import argparse

from src.extraction.gee_extractor import GEEExtractor
from src.loading.data_loader import DataLoader
from src.transformation.geospatial_transformer import GeospatialTransformer
from src.utils.file_utils import create_directories, load_config
from src.utils.gee_auth import initialize_gee
from src.utils.logger import setup_logger


def run_etl_pipeline(
    config_path: str = "config/config.yaml",
    start_year: int | None = None,
    end_year: int | None = None,
) -> None:
    """
    Main ETL orchestration function.
    """
    config = load_config(config_path)
    if start_year is not None:
        config["gee"]["start_year"] = start_year
    if end_year is not None:
        config["gee"]["end_year"] = end_year
    create_directories(config["paths"])

    logger = setup_logger(config["paths"]["logs"])
    logger.info("Starting Geospatial ETL Pipeline for Maharashtra.")

    try:
        initialize_gee(logger, project=config["gee"].get("project"))

        extractor = GEEExtractor(config, logger)
        transformer = GeospatialTransformer(logger)
        loader = DataLoader(config, logger)

        districts = extractor.get_maharashtra_districts()
        district_metadata = extractor.extract_district_metadata(districts)
        loader.save_raw_dataframe(district_metadata, "maharashtra_districts_metadata")
        loader.save_geojson(districts, "maharashtra_district_boundaries")

        ndvi_df = extractor.calculate_ndvi(districts)
        loader.save_raw_dataframe(ndvi_df, "raw_ndvi")

        lst_df = extractor.calculate_lst(districts)
        loader.save_raw_dataframe(lst_df, "raw_lst")

        rainfall_df = extractor.calculate_rainfall(districts)
        loader.save_raw_dataframe(rainfall_df, "raw_rainfall")

        water_df = extractor.calculate_water_body_area(districts)
        loader.save_raw_dataframe(water_df, "raw_water_body")

        urban_df = extractor.calculate_urban_area(districts)
        loader.save_raw_dataframe(urban_df, "raw_urban_expansion")

        final_df = transformer.merge_metrics(
            ndvi_df,
            lst_df,
            rainfall_df,
            water_df,
            urban_df,
        )
        final_df = transformer.add_change_metrics(final_df)

        loader.save_dataframe(final_df, "maharashtra_geospatial_analytics")
        logger.info("Geospatial ETL Pipeline completed successfully.")

    except Exception:
        logger.exception("Pipeline failed.")
        raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the geospatial ETL pipeline.")
    parser.add_argument(
        "--config",
        default="config/config.yaml",
        help="Path to the YAML config file.",
    )
    parser.add_argument("--start-year", type=int, help="Override config start year.")
    parser.add_argument("--end-year", type=int, help="Override config end year.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_etl_pipeline(
        config_path=args.config,
        start_year=args.start_year,
        end_year=args.end_year,
    )
