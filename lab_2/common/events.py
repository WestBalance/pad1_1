from contextlib import asynccontextmanager
from threading import Event, Thread
import logging
import pika

QUEUE = "TaskCreated"
logging.getLogger("pika").setLevel(logging.CRITICAL)


def connect(cfg):
    return pika.BlockingConnection(
        pika.ConnectionParameters(
            host=cfg.rabbit_host,
            port=cfg.rabbit_port,
            credentials=pika.PlainCredentials(
                cfg.rabbitmq_default_user, cfg.rabbitmq_default_pass
            ),
            socket_timeout=3,
            stack_timeout=6,
            blocked_connection_timeout=5,
            heartbeat=30,
        )
    )


def worker(cfg, log, process):
    def run(stop):
        while not stop.is_set():
            connection = None
            try:
                connection = connect(cfg)
                channel = connection.channel()
                channel.queue_declare(queue=QUEUE, durable=True)
                process(channel, stop)
            except Exception as error:
                log(f"RabbitMQ worker: {type(error).__name__}, retry in 2s", "ERROR")
                stop.wait(2)
            finally:
                if connection and connection.is_open:
                    try:
                        connection.close()
                    except pika.exceptions.AMQPError:
                        pass

    @asynccontextmanager
    async def lifespan(app):
        stop = Event()
        thread = Thread(target=run, args=(stop,), daemon=True)
        thread.start()
        try:
            yield
        finally:
            stop.set()
            thread.join(7)

    return lifespan
