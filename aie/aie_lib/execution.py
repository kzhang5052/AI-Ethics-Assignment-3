"""Bounded concurrent work: never queue a whole paid experiment in advance."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


def execute_jobs(items, fn, workers, stop_event):
    if workers < 1:
        raise ValueError("workers must be at least 1")
    iterator = iter(items)
    pool = ThreadPoolExecutor(max_workers=workers)
    pending = set()
    try:
        for _ in range(workers):
            item = next(iterator, None)
            if item is not None:
                pending.add(pool.submit(fn, item))
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            # Inspect all completed futures before submitting more work: one may be fatal.
            results = [f.result() for f in done]
            for result in results:
                yield result
            for _ in done:
                if stop_event.is_set():
                    break
                item = next(iterator, None)
                if item is not None:
                    pending.add(pool.submit(fn, item))
    except BaseException:
        stop_event.set()
        for future in pending:
            future.cancel()
        raise
    finally:
        # HTTP requests already in flight may finish and save their result. Queued work is cancelled.
        pool.shutdown(wait=True, cancel_futures=True)
