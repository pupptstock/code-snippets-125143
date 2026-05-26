"""Retry decorator with exponential backoff.

Usage:
    @retry(max_attempts=3, base_delay=1.0, backoff_factor=2.0, exceptions=(ValueError, ConnectionError))
    def fetch_data(url):
        ...

    # Uses defaults: 3 attempts, 1s base delay, factor of 2, catches Exception
    @retry()
    def flaky_operation():
        ...
"""

import functools
import time
import logging

logger = logging.getLogger(__name__)


def retry(max_attempts=3, base_delay=1.0, backoff_factor=2.0, exceptions=(Exception,)):
    """Decorator that retries a function on failure with exponential backoff.

    Args:
        max_attempts: Maximum number of times to call the function.
        base_delay: Initial delay in seconds between retries.
        backoff_factor: Multiplier applied to the delay after each retry.
        exceptions: Tuple of exception types that trigger a retry.

    Raises:
        The last exception encountered if all attempts are exhausted.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = base_delay
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exception = exc
                    if attempt == max_attempts:
                        logger.error(
                            "%s failed after %d attempts: %s",
                            func.__name__, max_attempts, exc,
                        )
                        raise
                    logger.warning(
                        "%s attempt %d/%d failed (%s), retrying in %.1fs…",
                        func.__name__, attempt, max_attempts, exc, delay,
                    )
                    time.sleep(delay)
                    delay *= backoff_factor
            raise last_exception  # unreachable, but keeps type checkers happy

        return wrapper

    return decorator


if __name__ == "__main__":
    call_count = 0

    @retry(max_attempts=4, base_delay=0.1, exceptions=(RuntimeError,))
    def unstable_task():
        """Simulates a function that fails a few times before succeeding."""
        global call_count
        call_count += 1
        if call_count < 3:
            raise RuntimeError(f"Transient failure (attempt {call_count})")
        return "success"

    logging.basicConfig(level=logging.INFO)
    result = unstable_task()
    print(f"Result: {result} (took {call_count} attempts)")
