"""
Netwerken en Systeembeveiliging
Lab 6 - Distributed Sensor Network
Definitions and message format
"""

import struct

# These are the message types.
MSG_PING = 0  # Multicast ping.
MSG_PONG = 1  # Unicast pong.
MSG_ECHO = 2  # Unicast echo.
MSG_ECHO_REPLY = 3  # Unicast echo reply.

# These are the echo operations.
OP_NOOP = 0  # Do nothing.
OP_SIZE = 1  # Compute the size of network.
OP_SUM = 2  # Compute the sum of all sensor values.
OP_MIN = 3  # Compute the lowest sensor value.
OP_MAX = 4  # Compute the highest sensor value.
OP_SAME = 5  # Compute the number of sensors with the same value.

# This is used to pack message fields into a binary format: nine integers and one
# float, in network byte order.
message_format = struct.Struct("!9if")

# Length of a message in bytes.
message_length = message_format.size


# The arguments are the fields of the message format.
# pylint: disable-next=too-many-arguments,too-many-positional-arguments
def message_encode(msg_type, sequence, initiator, neighbor, operation=0, capability=0, decay=0, payload=0):
    """
    Encodes message fields into a binary format.
    msg_type: The message type.
    sequence: The wave sequence number.
    initiator: An (x, y) tuple with the position of the node that started the
    ping or echo wave.
    neighbor: An (x, y) tuple with the position of the node that sends this
    message.
    operation: The echo operation.
    capability: The signal strength of the sender.
    decay: The decay rate of the sender.
    payload: Echo operation data (a number).
    Returns: A binary string in which all parameters are packed.
    """
    ix, iy = initiator
    nx, ny = neighbor
    return message_format.pack(msg_type, sequence, ix, iy, nx, ny, operation, capability, decay, payload)


def message_decode(buffer):
    """
    Decodes a binary message string to Python objects.
    buffer: The binary string to decode.
    Returns: A tuple containing all the unpacked message fields.
    """
    msg_type, sequence, ix, iy, nx, ny, operation, capability, decay, payload = message_format.unpack(buffer)
    return msg_type, sequence, (ix, iy), (nx, ny), operation, capability, decay, payload
