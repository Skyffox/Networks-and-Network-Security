"""
Netwerken en Systeembeveiliging Lab 6 - Distributed Sensor Network

DESCRIPTION:
In this file we try to make a peer-to-peer program that simulates a sensor node
in a distributed system. Every node is defined by its position in a 100x100
grid. To communicate, a node must first discover its neighbors. Nodes
communicate by sending messages. The format of these messages is predetermined
and described in sensor.py.

A node finds its neighbours with a multicast ping. Every node that is in range
answers with a pong. To compute something about the whole network, a node starts
an echo wave: the echo spreads from neighbour to neighbour, and the replies come
back along the same way. Every node combines the replies with its own value, so
the node that started the wave (the initiator) receives the final result.
"""

import argparse
import math
import select
import socket
import sys
import time
from dataclasses import dataclass, field
from random import randint

from gui import MainWindow
from sensor import (
    MSG_ECHO,
    MSG_ECHO_REPLY,
    MSG_PING,
    MSG_PONG,
    OP_MAX,
    OP_MIN,
    OP_NOOP,
    OP_SAME,
    OP_SIZE,
    OP_SUM,
    message_decode,
    message_encode,
    message_length,
)

# The commands that start an echo wave.
ECHO_COMMANDS = {
    "echo": OP_NOOP,
    "size": OP_SIZE,
    "sum": OP_SUM,
    "same": OP_SAME,
    "min": OP_MIN,
    "max": OP_MAX,
}

HELP_MESSAGE = """Commands:
help : prints a helpful message.
ping : Sends a multicast ping message.
list : Lists all known neighbours with their position and IP:port address.
move : Moves the node by choosing a new position randomly.
decay <1-5> : Set the decay rate of the strength of the sensor.
strength <10-100> : Set the strength of the sensor.
echo : Initiate an echo wave.
size : Computes the size of the network.
value : The node chooses a new random sensor value.
sum : Computes the sum of all sensor values.
same : Computes the number of other sensors with the same value.
min : Computes the minimum of all sensor values.
max : Computes the maximum of all sensor values.
"""


@dataclass
class Wave:
    """
    The state of an echo wave in one node. Parent is the address the wave came
    from, or None if this node is the initiator. Pending is the number of
    replies we are still waiting for.
    """

    parent: tuple
    operation: int
    pending: int
    results: list = field(default_factory=list)


# A node simply has this many properties.
class Node:
    """
    A sensor node: its position and settings, its neighbours, and the echo waves
    it takes part in. An address is always an (ip, port) tuple.
    """

    # One argument per property of the node.
    def __init__(self, peer, mcast_addr, window, position, strength, decay, value):
        self.peer = peer
        self.mcast_addr = mcast_addr
        self.window = window
        self.position = position
        self.range = strength
        self.decay = decay
        self.value = value
        # The position of every neighbour, by address.
        self.neighbours = {}
        # The neighbours that responded to the last ping.
        self.responded = set()
        # All waves we have seen, by (initiator, sequence). Finished waves are
        # kept, to recognize echos that arrive late.
        self.waves = {}
        # A random start, so a restarted node does not repeat its old waves.
        self.sequence = randint(0, 1_000_000)

    # The arguments are the fields of a message.
    def send(self, address, msg_type, sequence=0, initiator=None, op=0, payload=0):
        """
        Sends a message to an address, by default with ourselves as initiator.
        """
        message = message_encode(msg_type, sequence, initiator or self.position, self.position, op, self.range, self.decay, payload)
        self.peer.sendto(message, address)

    def ping(self):
        """
        Searches for neighbours, and forgets about the neighbours that did not
        respond to the previous ping.
        """
        self.neighbours = {address: position for address, position in self.neighbours.items() if address in self.responded}
        self.responded.clear()
        self.send(self.mcast_addr, MSG_PING)

    def move(self, position):
        """
        Moves to a new position and searches for the neighbours over there.
        """
        self.position = position
        self.neighbours.clear()
        self.ping()

    def echo(self, op):
        """
        Starts an echo wave.
        """
        # For 'same', the other nodes need our value to compare it with theirs.
        payload = self.value if op == OP_SAME else 0
        self.start_wave(self.position, self.sequence, op, payload, None)
        self.sequence += 1

    def start_wave(self, initiator, sequence, op, payload, parent):
        """
        Sends an echo message to all neighbours, except to the one we received
        it from. Without other neighbours the wave is immediately finished.
        """
        targets = [address for address in self.neighbours if address != parent]
        wave = Wave(parent, op, len(targets))
        # The initiator does not count itself for the 'same' operation.
        if parent or op != OP_SAME:
            wave.results.append(self.contribution(op, payload))
        self.waves[initiator, sequence] = wave

        for address in targets:
            self.send(address, MSG_ECHO, sequence, initiator, op, payload)
        if not targets:
            self.finish_wave(initiator, sequence, wave)

    def finish_wave(self, initiator, sequence, wave):
        """
        Sends the result of a wave to its parent. The initiator shows it.
        """
        # The results are our own contribution and the replies we received.
        if wave.operation == OP_MIN:
            result = min(wave.results)
        elif wave.operation == OP_MAX:
            result = max(wave.results)
        else:
            result = sum(wave.results)

        if wave.parent:
            self.send(
                wave.parent,
                MSG_ECHO_REPLY,
                sequence,
                initiator,
                wave.operation,
                result,
            )
        else:
            self.window.writeln(
                f"echo {sequence} received of operation {wave.operation} "
                f"with payload {result}"
            )

    def contribution(self, op, payload):
        """
        Returns the value this node adds to the result of an operation.
        """
        if op == OP_SIZE:
            return 1
        if op in (OP_SUM, OP_MIN, OP_MAX):
            return self.value
        if op == OP_SAME:
            return int(payload == self.value)
        return 0

    def handle_message(self, data, address):
        """
        Here we handle all messages. If a ping is received from a node that is
        in range, we send a pong back. The nodes that send us a pong are our
        neighbours. An echo message is forwarded to all other neighbours. When
        they all replied, we send an echo reply back to the sender of the echo
        message. When the initiator received all replies the echo terminates.
        """
        msg_type, sequence, initiator, sender, op, strength, decay, payload = data
        # We also receive our own multicast pings. Nodes are identified by their
        # position, so we ignore everything that comes from our position.
        if sender == self.position:
            return

        if msg_type == MSG_PING:
            if in_range(initiator, self.position, strength, decay):
                self.send(address, MSG_PONG, initiator=initiator)
        elif msg_type == MSG_PONG:
            # Ignore late responses to a ping from before we moved.
            if initiator == self.position:
                self.neighbours[address] = sender
                self.responded.add(address)
        elif msg_type == MSG_ECHO:
            if (initiator, sequence) in self.waves:
                # We are already part of this wave, so do not count us twice.
                # Our own value makes no difference to a minimum or maximum.
                result = self.value if op in (OP_MIN, OP_MAX) else 0
                self.send(address, MSG_ECHO_REPLY, sequence, initiator, op, result)
            else:
                self.start_wave(initiator, sequence, op, payload, address)
        elif msg_type == MSG_ECHO_REPLY:
            wave = self.waves.get((initiator, sequence))
            if wave and wave.pending > 0:
                wave.results.append(payload)
                wave.pending -= 1
                if wave.pending == 0:
                    self.finish_wave(initiator, sequence, wave)


def random_position(n):
    """
    Returns a random position in an NxN grid.
    """
    return randint(0, n), randint(0, n)


def in_range(sender, receiver, strength, decay):
    """
    Calculates the distance between two nodes and checks if the signal of the
    sender is strong enough to reach the receiver. The signal loses 'decay' of
    its strength for every unit of distance.
    """
    return strength - decay * math.dist(sender, receiver) > 0


def parse_number(text, low, high):
    """
    Returns the text as a whole number, or None if it is not a number between
    low and high.
    """
    try:
        number = int(float(text))
    except (ValueError, OverflowError):
        return None
    return number if low <= number <= high else None


# One branch per command.
def parse_command(line, node, grid_size):
    """
    The command handler, we check for a certain keyword in the line and execute
    the proper command.
    """
    window = node.window
    command, _, argument = line.strip().partition(" ")

    if command in ECHO_COMMANDS:
        node.echo(ECHO_COMMANDS[command])
    elif command == "help":
        window.writeln(HELP_MESSAGE)
    elif command == "ping":
        node.ping()
    elif command == "list":
        window.writeln(f"{len(node.neighbours)} neighbour(s)")
        for (host, port), position in node.neighbours.items():
            window.writeln(f"{position} at {host}:{port}")
    elif command == "move":
        node.move(random_position(grid_size))
        window.writeln(f"My new position is {node.position}")
    elif command == "value":
        node.value = randint(50, 100)
        window.writeln(f"My new sensor value is: {node.value}")
    elif command == "decay":
        decay = parse_number(argument, 1, 5)
        if decay is None:
            window.writeln("The decay rate must be a number from 1 to 5")
        else:
            node.decay = decay
            window.writeln(f"The new decay rate is: {decay}")
    elif command == "strength":
        strength = parse_number(argument, 10, 100)
        if strength is None:
            window.writeln("The strength must be a number from 10 to 100")
        else:
            node.range = strength
            window.writeln(f"My new sensor strength is: {strength}")
    else:
        window.writeln(f"Unknown command: {line} (try help)")


def create_sockets(mcast_addr):
    """
    Returns a socket that listens for multicast messages, and a peer-to-peer
    socket that sends all messages and receives the unicast messages.
    """
    # On Windows we only use the loopback interface, so all nodes have to run on
    # the same machine.
    host = "127.0.0.1" if sys.platform == "win32" else "0.0.0.0"
    interface = socket.inet_aton(host)

    mcast = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    # Sets the socket address as reusable so you can run multiple instances
    # of the program on the same machine at the same time.
    mcast.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if sys.platform == "win32":  # Windows cannot bind to a multicast address.
        mcast.bind((host, mcast_addr[1]))
    else:
        mcast.bind(mcast_addr)
    # Subscribe the socket to multicast messages from the given address.
    mreq = socket.inet_aton(mcast_addr[0]) + interface
    mcast.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    peer = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    # Multicast messages can pass at most 5 routers.
    peer.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 5)
    # Send multicast messages to the interface we are listening on.
    peer.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, interface)
    # Port 0 lets the operating system choose a free port.
    peer.bind((host, 0))
    return mcast, peer


# One argument per command line setting.
def main(mcast_addr, sensor_pos, sensor_range, sensor_decay, sensor_val, grid_size, ping_period):
    """
    mcast_addr: udp multicast (ip, port) tuple.
    sensor_pos: (x,y) sensor position tuple.
    sensor_range: range of the sensor ping (radius).
    sensor_decay: decay rate of the signal strength.
    sensor_val: sensor value.
    grid_size: length of the side of the grid (which is always square).
    ping_period: time in seconds between multicast pings (0 = off).

    In the event loop we send a ping every period. We read our sockets for
    messages and send them to our message handler. If the user typed a command
    in the GUI then it is sent to the command handler.
    """
    mcast, peer = create_sockets(mcast_addr)

    window = MainWindow()
    host, port = peer.getsockname()
    window.writeln(f"my address is {host}:{port}")
    window.writeln(f"my position is {sensor_pos}")
    window.writeln(f"my sensor value is {sensor_val}")

    node = Node(peer, mcast_addr, window, sensor_pos, sensor_range, sensor_decay, sensor_val)
    next_ping = time.monotonic()

    while window.update():
        if ping_period > 0 and time.monotonic() >= next_ping:
            node.ping()
            next_ping = time.monotonic() + ping_period

        readable, _, _ = select.select([mcast, peer], [], [], 0.01)
        for s in readable:
            try:
                data, address = s.recvfrom(1024)
            except ConnectionResetError:
                # Windows reports here that a neighbour has quit.
                continue
            # Ignore data that cannot be one of our messages.
            if len(data) == message_length:
                node.handle_message(message_decode(data), address)

        line = window.getline()
        if line:
            parse_command(line, node, grid_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--group", help="multicast group", default="224.1.1.1")
    p.add_argument("--port", help="multicast port", default=50000, type=int)
    p.add_argument("--pos", help="x,y sensor position", default=None)
    p.add_argument("--grid", help="size of grid", default=100, type=int)
    p.add_argument("--range", help="sensor range", default=50, type=int)
    p.add_argument("--value", help="sensor value (negative=random)", default=50, type=int)
    p.add_argument("--decay", help="decay rate", default=1, type=int, choices=range(1, 6))
    p.add_argument(
        "--period",
        help="period between autopings (0=off)",
        default=5,
        type=int,
    )
    args = p.parse_args()
    if args.pos:
        try:
            x, y = (int(n) for n in args.pos.split(","))
        except ValueError:
            p.error("--pos must look like 10,20")
        pos = (x, y)
    else:
        pos = random_position(args.grid)
    sensor_value = args.value if args.value >= 0 else randint(0, 100)
    main((args.group, args.port), pos, args.range, args.decay, sensor_value, args.grid, args.period)
