# Smart-Screen logger (replaces upstream library/log.py)
import logging
import sys
from logging.handlers import RotatingFileHandler

from core.paths import LOG_PATH

_handlers = [RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=1, encoding="utf-8")]
if sys.stderr is not None:  # a windowed exe has no stderr
    _handlers.append(logging.StreamHandler())
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=_handlers,
    datefmt="%Y-%m-%d %H:%M:%S")
logger = logging.getLogger("smartscreen")
logger.setLevel(logging.INFO)
