import ee


def initialize_gee(logger, project: str | None = None) -> None:
    """
    Initialize Google Earth Engine.
    Assumes Earth Engine authentication has already been completed.
    """
    try:
        kwargs = {"project": project} if project else {}
        ee.Initialize(**kwargs)
        logger.info("Google Earth Engine initialized successfully.")
    except Exception as error:
        logger.error("Google Earth Engine initialization failed.")
        logger.error(
            "Authenticate with `earthengine authenticate` and ensure your "
            "Earth Engine project is set in config/config.yaml if required."
        )
        logger.error(str(error))
        raise
