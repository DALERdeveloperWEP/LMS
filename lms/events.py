import logging

logger = logging.getLogger('lms.events')


def dispatch_event(event_name, payload):
    """
    Simulates sending integration events to other microservices (e.g., via RabbitMQ or Kafka).
    Logs the event payload to stdout/logs.
    """
    message = f"INTEGRATION EVENT DISPATCHED: [{event_name}] -> Payload: {payload}"
    logger.info(message)
    print(message, flush=True)
