# Networks and Network Security – Lab assignments

Solutions to the lab assignments of the 2017 course *Networks and Network
Security* at the University of Amsterdam. Every lab is independent of the others:

| Lab | Subject | What it does |
| --- | --- | --- |
| 2 | HTTP server | A small web server on plain sockets, for GET requests and CGI scripts |
| 3 | Chat room | A chat server and a GUI client, connected with TLS |
| 4 | TCP congestion window | Finds and plots the congestion control states in a trace file |
| 5 | Network topology | Shortest paths and link failures in a real network on Java, Indonesia |
| 6 | Sensor network | Peer-to-peer nodes that find each other with multicast and compute results with an echo algorithm |


## Requirements

- Python 3.10 or newer
- Tkinter for the windows of labs 3 and 6. It is part of Python on Windows; on
  Debian/Ubuntu use `sudo apt install python3-tk`.
- The packages in `requirements.txt`, for labs 4 and 5 only
- Wireshark, only to open the capture files of lab 1

Install the packages, preferably in a virtual environment:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux and macOS
python -m pip install -r requirements.txt
```

## How to run

Run the commands from the root of the project. Add `--help` to a command of lab
2, 3, 4 or 6 to see its options.

### Lab 2 – HTTP server

```
python lab2_files/server.py
```

Open <http://localhost:8080>. The CGI script is at
<http://localhost:8080/cgi-bin/test.py?name=value>. The form on `email.html` gives
a 404, because its script `email.py` is not part of this project.

### Lab 3 – Chat room

Start the server, and then one or more clients in other terminals:

```
python lab3_files/server.py
python lab3_files/client.py
```

Type `/help` in the chat for a list of commands.

The server needs a private key (`server.key`) and a self-signed certificate
(`server.crt`), which is the only certificate the client trusts. They are not in Git,
because a private key has to stay private. If you do not have them, or if the
certificate has expired, create a new pair by running this in `lab3_files` (in Git
Bash, put `MSYS_NO_PATHCONV=1` in front of it):

```
openssl req -x509 -newkey rsa:2048 -nodes -keyout server.key -out server.crt -sha256 -days 3650 -subj "/C=NL/CN=localhost" -addext "subjectAltName=DNS:localhost" -addext "keyUsage=critical,digitalSignature,keyCertSign"
```

### Lab 4 – TCP congestion window

```
python lab4_files/lab4-9.py lab4_files/trace-tahoe.log
python lab4_files/lab4-9.py lab4_files/trace-newreno.log
```

### Lab 5 – Network topology

```
python lab5_files/lab5-9.py
```

### Lab 6 – Sensor network

Start several nodes, each in its own terminal. These three are in a line, where
only the middle one can reach both others:

```
python lab6_files/lab6.py --pos 0,0 --value 10
python lab6_files/lab6.py --pos 40,0 --value 20
python lab6_files/lab6.py --pos 80,0 --value 30
```

After a few seconds, type `list`, `size` or `sum` in one of the windows, or `help`
for all commands. Every node needs a different position, because nodes are
identified by it. On Windows, all nodes have to run on the same computer.

## Project layout

```
├── README.md
├── .gitignore              Files that Git should skip
├── requirements.txt        Packages for labs 4 and 5
├── .pylintrc               Pylint rules
├── lab2_files/
│   ├── server.py           HTTP server
│   ├── cgi-bin/test.py     CGI script that shows its environment variables
│   └── public_html/        Static files
├── lab3_files/
│   ├── server.py           Chat server
│   ├── client.py           Chat client
│   ├── gui.py              Window with a prompt (same file as in lab 6)
│   └── server.*            TLS certificate and private key (not in Git)
├── lab4_files/
│   ├── lab4-9.py           Trace analysis and plot
│   └── trace-*.log         Traces of TCP Tahoe and TCP NewReno
├── lab5_files/
│   ├── lab5-9.py           Topology analysis
│   └── topology.gml        The network
└── lab6_files/
    ├── lab6.py             Sensor node
    ├── sensor.py           Message format
    └── gui.py              Window with a prompt (same file as in lab 3)
```