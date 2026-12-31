"""
Lab 3 - Chat Room (Server)

DESCRIPTION: The server handles all the messages coming from the clients
connected to the server. Some commands are given in the messages and those
are handled here. The basic structure of a message is as follows:
[localtime] user_nickname says: message.
"""

import argparse
import select
import socket
import ssl
import sys
from pathlib import Path
from time import strftime

BASE_DIR = Path(__file__).resolve().parent
BUFFER_SIZE = 16384  # The maximum size of a TLS record.
CLIENT_TIMEOUT = 2  # Seconds an unresponsive client can delay the server.
SERVER_NAME = "Julius_Server"

HELP_MESSAGE = """Commands:
/nick <user> : Set a new nickname for <user>.
/say <text> : Every user receives <text>.
/whisper <user> <text> : Only <user> will receive <text>.
/list : The user gets a list of all connected users.
/help or /? : Prints a message with all possible commands.
/me <text> : Print a message in the form <user> <text>.
/whois <user> : Print information about <user>.
/filter <word> : Filter <word> from every message.
/banlist : Gives a list of currently banned words.
"""


def create_socket(port):
    """
    This method creates a listening socket for the localhost and returns it.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # On Windows this option would allow two servers to share the same port.
    if sys.platform != "win32":
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("localhost", port))
    s.listen()
    return s


def give_time():
    """
    This method returns the current local time.
    """
    return strftime("[%H:%M:%S]")


class ChatServer:
    """
    Keeps track of the connected users and handles their messages. Users is a
    dictionary from the socket of every user to their nickname. Banned_words is
    a list of words that are removed from every message.
    """

    def __init__(self, port):
        # Contains the certificate that proves our identity to the clients.
        self.context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        self.context.load_cert_chain(BASE_DIR / "server.crt", BASE_DIR / "server.key")
        self.socket = create_socket(port)
        self.users = {}
        # Counts everyone who ever connected, to give out unique nicknames.
        self.user_count = 0
        self.banned_words = []

    def send(self, client, message):
        """
        Sends a message to one user, who is disconnected if that fails.
        """
        try:
            client.sendall(f"{give_time()} {message}".encode())
        except OSError:
            self.disconnect(client)

    def send_to_all(self, message):
        """
        Sends a message to all connected users.
        """
        # Loop over a copy, because send() can remove users.
        for client in list(self.users):
            self.send(client, message)

    def find_user(self, nickname):
        """
        Returns the socket of the user with this nickname, or None.
        """
        for client, name in self.users.items():
            if name == nickname:
                return client
        return None

    def set_nickname(self, client, nickname):
        """
        Gives a new nickname to the user.
        """
        if nickname == SERVER_NAME or self.find_user(nickname):
            self.send(client, "This nickname already exists")
            return
        self.send_to_all(f"{self.users[client]} changed his name to: {nickname}")
        # The user is already gone if sending the message to them failed.
        if client in self.users:
            self.users[client] = nickname

    def whois_user(self, client, nickname):
        """
        Sends the ip address and port of the specified user.
        """
        user = self.find_user(nickname)
        if not user:
            self.send(client, "User does not exist")
            return
        try:
            host, port = user.getpeername()
        except OSError:
            # The connection was lost, but we did not notice that before.
            self.disconnect(user)
            self.send(client, "User does not exist")
        else:
            self.send(client, f"{nickname} is {host}:{port}")

    def whisper(self, client, nickname, text):
        """
        Sends a message to a specific connected user.
        """
        user = self.find_user(nickname)
        if user:
            self.send(user, f"{self.users[client]} whispers: {text}")
        else:
            self.send(client, "User does not exist")

    def update_filter(self, client, word):
        """
        Adds a word to the list of banned words, and tells every connected user
        which word was banned.
        """
        if word in self.banned_words:
            self.send(client, "This word is already in the banned list")
        else:
            self.banned_words.append(word)
            self.send_to_all(f"Alert: '{word}', has been filtered.")

    def ban_list(self, client):
        """
        Sends a list of all the banned words.
        """
        if self.banned_words:
            self.send(client, "Banned words: " + ", ".join(self.banned_words))
        else:
            self.send(client, "There are no banned words.")

    def filter_message(self, text):
        """
        Removes any banned words from a text.
        """
        return " ".join(w for w in text.split(" ") if w not in self.banned_words)

    def handle_message(self, client, data):
        """
        Method that sees if any commands were given by a user, and calls the
        correct method to handle the command. Everything else is sent to all
        users.
        """
        # For example: "/whisper bob hi" has the command "/whisper", the text
        # "bob hi" and the words ["bob", "hi"].
        command, _, text = data.partition(" ")
        words = text.split()

        if command in ("/nick", "/whois", "/filter", "/whisper") and not words:
            self.send(client, f"{command} needs an argument, see /help")
        elif command in ("/help", "/?"):
            self.send(client, HELP_MESSAGE)
        elif command == "/banlist":
            self.ban_list(client)
        elif command == "/nick":
            self.set_nickname(client, words[0])
        elif command == "/list":
            names = [SERVER_NAME, *self.users.values()]
            self.send(client, "Users:\n" + "\n".join(names))
        elif command == "/whois":
            self.whois_user(client, words[0])
        elif command == "/filter":
            self.update_filter(client, words[0])
        elif command == "/whisper":
            # The message is everything after the nickname.
            message = text.lstrip().partition(" ")[2]
            self.whisper(client, words[0], self.filter_message(message))
        elif command == "/me":
            self.send_to_all(f"{self.users[client]} {self.filter_message(text)}")
        else:
            # A normal message, with or without "/say" in front of it.
            message = self.filter_message(text if command == "/say" else data)
            self.send_to_all(f"{self.users[client]} says: {message}")

    def connect(self):
        """
        Accepts a new user and sets up the encrypted connection.
        """
        conn = None
        try:
            conn, _ = self.socket.accept()
            conn.settimeout(CLIENT_TIMEOUT)
            # This also does the TLS handshake with the client.
            client = self.context.wrap_socket(conn, server_side=True)
        except OSError as error:
            print(f"Connection failed: {error}")
            if conn:
                conn.close()
            return
        self.users[client] = f"User_{self.user_count}"
        self.user_count += 1

    def disconnect(self, client):
        """
        Forgets about a user and closes the connection.
        """
        self.users.pop(client, None)
        client.close()

    def receive(self, client):
        """
        Reads and handles a message of a user.
        """
        # Every message is sent as one TLS record, and we receive one record at a
        # time. That is why messages do not need a separator.
        try:
            data = client.recv(BUFFER_SIZE)
        except TimeoutError:
            # The client sent TLS data that does not contain a message.
            return
        except OSError:
            data = b""

        # Receiving nothing means that the connection was closed.
        if data:
            self.handle_message(client, data.decode(errors="replace"))
        else:
            self.disconnect(client)

    def run(self):
        """
        Waits for new users and messages, and handles them.
        """
        while True:
            # The timeout makes it possible to use Ctrl+C on Windows.
            sockets = [self.socket, *self.users]
            readable, _, _ = select.select(sockets, [], [], 1)
            for s in readable:
                if s is self.socket:
                    self.connect()
                # Skip users that were disconnected earlier in this loop.
                elif s in self.users:
                    self.receive(s)


def serve(port):
    """
    Chat server entry point.
    port: The port to listen on.
    """
    server = ChatServer(port)
    print(f"Chat server on localhost:{port} (press Ctrl+C to stop)")
    server.run()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", help="port to listen on", default=12345, type=int)
    args = p.parse_args()
    try:
        serve(args.port)
    except KeyboardInterrupt:
        print("Server stopped")
