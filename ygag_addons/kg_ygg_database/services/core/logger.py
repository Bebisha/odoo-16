LOG_LEVEL = "DEBUG"
LOGGER_HANDLER = "logging.StreamHandler"


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "logging.Formatter",
            "datefmt": "%Y-%m-%dT%H:%M:%SZ",
            "format": "[%(asctime)s] %(levelname)s %(name)s %(message)s"
        },
    },
    "handlers": {
        "logging_handler": {
            "level": LOG_LEVEL,
            "formatter": "default",
            "class": LOGGER_HANDLER,
            "stream": "ext://sys.stdout",
        },
    },
    "loggers": {
        "kg_ygg_database.services.db": {
            "handlers": ["logging_handler"],
            "level": LOG_LEVEL,
            "propagate": False,
        }
    },
}


def init_logger():
    import logging.config

    logging.config.dictConfig(LOGGING)
