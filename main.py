import sys
import time
import asyncio
import traceback

from classes import Config, FileStore, Worker, Output


run_output = Output("INFO")
error_output = Output("ERROR")


def line():
    run_output.log("=" * 50)


def show_config(cookie_count):
    line()
    run_output.log("RUN START")
    run_output.log(f"Threads : {Config.THREADS}")
    run_output.log(f"API Key : ***{Config.API_KEY[-4:]}")
    run_output.log(f"Cookies : {cookie_count}")
    line()


def show_summary(total, stats, elapsed):
    line()
    run_output.log("RUN DONE")
    run_output.log(f"Time    : {elapsed:.1f}s")
    run_output.log(f"Total   : {total}")
    run_output.log(f"Success : {stats['success']}")
    run_output.log(f"Failed  : {stats['failed']}")
    line()


async def main():
    if not Config.API_KEY:
        error_output.log("ABORT — api_key empty in config.json")
        sys.exit(1)

    cookies = FileStore.load_cookies()

    if not cookies:
        error_output.log(f"ABORT — no cookies in {Config.COOKIE_FILE}")
        sys.exit(1)

    queue = list(cookies)
    stats = {"success": 0, "failed": 0}

    show_config(len(cookies))

    start_time = time.time()
    worker_count = min(Config.THREADS, len(queue))

    workers = [
        Worker(worker_id, queue, stats)
        for worker_id in range(1, worker_count + 1)
    ]

    await asyncio.gather(*[worker.run() for worker in workers])

    elapsed = time.time() - start_time
    show_summary(len(cookies), stats, elapsed)

    sys.exit(1 if stats["failed"] > 0 else 0)


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        error_output.log("RUN INTERRUPTED")
        sys.exit(1)

    except Exception as error:
        error_output.log(f"RUN FATAL — {error}")
        traceback.print_exc()
        sys.exit(1)
