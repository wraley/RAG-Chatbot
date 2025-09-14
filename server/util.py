import time
import logging
from functools import wraps

log = logging.getLogger('rag')

METRICS = {}

def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        func_name = func.__name__
        latency = round(end - start, 4)

        log.debug(f"{func_name} took {latency} seconds")

        METRICS[f"{func_name}.time"] = latency
        return result
    return wrapper

def setup_logging(verbose=False):
    """Configure logging based on verbosity level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=logging.WARNING,
        format='%(asctime)s - %(name)s - %(filename)s:%(lineno)d - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    log.setLevel(level)

    # Set the logging level for a specific dependency logger (e.g., 'urllib3')
    logging.getLogger('pypdf').setLevel(logging.ERROR)
