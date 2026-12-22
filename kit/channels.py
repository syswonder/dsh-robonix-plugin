"""Small typed RPC helper for raw Robonix Python programs."""
from robonix_api import ATLAS, Transport


def connect(consumer, path):
    contract = "robonix/" + path
    cap = ATLAS.find_unique_capability(contract_id=contract, transport=Transport.GRPC)
    return ATLAS.connect_channel(consumer_id=consumer, provider_id=cap.provider_id,
                                 contract_id=contract, transport=Transport.GRPC)


def call(consumer, path, args, timeout=10):
    with connect(consumer, path) as channel:
        return channel.call(args, timeout=timeout)
