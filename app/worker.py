import logging
import signal
from threading import Event

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.database import new_session
from app.services.jobs import run_once


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    stop = Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stop.set())
    settings = get_settings()
    while not stop.is_set():
        try:
            worked = run_once(new_session, settings)
        except SQLAlchemyError:
            # Error text may include connection credentials; keep the operational log generic.
            logging.getLogger("widget.worker").error("worker_database_unavailable")
            worked = False
        if not worked:
            stop.wait(settings.worker_poll_seconds)


if __name__ == "__main__":
    main()
