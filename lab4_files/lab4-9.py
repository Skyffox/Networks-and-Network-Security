"""
Lab 4 - TCP congestion window

DESCRIPTION: This file takes a file and reads the given time stamp and
congestion window. This program plots points when the congestion window enters
a new state. We follow the formulas given for the 'slow start' and
'congestion avoidance' states. When the current congestion window value does
not correspond to both these formulas then the current state is the
'fast recovery' state. When a new state is entered, the correct point is
plotted and a message is printed. We chose to plot the point when it was in the
state not when it was about to enter, that is why a 'timeout' always has a
congestion window of 536.
"""

import argparse
import sys

import matplotlib.pyplot as plt

SLOW_START = "slow start"
CONGESTION_AVOIDANCE = "congestion avoidance"
FAST_RECOVERY = "fast recovery"
TIMEOUT = "timeout"

# The color and the name in the legend of every state.
MARKERS = {
    SLOW_START: ("g", "Slow start"),
    CONGESTION_AVOIDANCE: ("b", "Congestion"),
    TIMEOUT: ("y", "Time out"),
    FAST_RECOVERY: ("k", "Fast recovery"),
}


def read_input(filename):
    """
    Returns the trace file as a list of (time, congestion window) tuples.
    """
    contents = []
    with open(filename) as f:
        for line in f:
            # Skip empty lines, and the comments at the top of the file.
            if line.strip() and "#" not in line:
                time, cwnd = line.split()[:2]
                contents.append((float(time), int(cwnd)))
    return contents


def find_transitions(contents):
    """
    This function compares the current congestion window to the previous
    congestion window and checks if it has switched to a different algorithm
    by looking at the corresponding formulas of the states (slow start,
    congestion avoidance and fast recovery).

    Returns a list of (time, congestion window, new state) tuples.
    """
    transitions = []
    if not contents:
        return transitions

    current_state = SLOW_START
    # The connection starts with a window of one segment.
    segment = previous_cwnd = contents[0][1]

    for time, cwnd in contents[1:]:
        if cwnd == segment:
            # A timeout is an event, it does not change the current state.
            transitions.append((time, cwnd, TIMEOUT))
        else:
            # Slow start: every ACK adds a whole segment to the window.
            if cwnd == previous_cwnd + segment:
                state = SLOW_START
            # Congestion avoidance: every ACK adds only a part of a segment, which
            # is about one segment per round trip.
            elif cwnd == int(previous_cwnd + segment * (segment / previous_cwnd)):
                state = CONGESTION_AVOIDANCE
            else:
                state = FAST_RECOVERY

            if state != current_state:
                transitions.append((time, cwnd, state))
                current_state = state

        previous_cwnd = cwnd

    return transitions


def print_transitions(transitions):
    """
    Prints a message for every transition.
    """
    for time, cwnd, state in transitions:
        if state == TIMEOUT:
            print(f"Timeout at {time}. Value of cwnd: {cwnd}")
        else:
            print(f"Transition at {time} to {state}. Value of cwnd: {cwnd}")


def plot(contents, transitions):
    """
    Plots the congestion window as a function of the time using matplotlib,
    with a colored point for every transition.
    """
    plt.plot([time for time, _ in contents], [cwnd for _, cwnd in contents], "r")
    # Plot the points per state, so that every state is in the legend once.
    for state, (color, label) in MARKERS.items():
        points = [(time, cwnd) for time, cwnd, s in transitions if s == state]
        plt.scatter(
            [time for time, _ in points],
            [cwnd for _, cwnd in points],
            s=150,
            c=color,
            label=label,
        )
    plt.xlabel("time (s)")
    plt.ylabel("cwnd value")
    plt.title("TCP congestion window")
    plt.grid(True)
    plt.xlim(left=0)
    plt.ylim(bottom=0)
    plt.legend()
    plt.show()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Plot a TCP congestion window trace.")
    p.add_argument("trace", help="trace file, for example trace-tahoe.log")
    args = p.parse_args()
    try:
        trace = read_input(args.trace)
    except (OSError, ValueError) as error:
        sys.exit(f"Cannot read the trace file: {error}")
    found = find_transitions(trace)
    print_transitions(found)
    plot(trace, found)
