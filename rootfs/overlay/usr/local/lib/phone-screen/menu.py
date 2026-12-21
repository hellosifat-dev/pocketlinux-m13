#!/usr/bin/python3
"""The menu of the buttons, as screen-button describes it in /run/phone-menu/state.json; ends when that goes."""
import json
import os
import sys
import time

STATE = "/run/phone-menu/state.json"
RUST, WHITE, DIM, CYAN, YELLOW = "33", "97", "90", "36", "93"
CHARS_SHOWN = 5          # on each side of the chosen key


def paint(text, color):
    return f"\033[{color}m{text}\033[0m"


def screen(data):
    out = ["", "", paint("── ", RUST) + paint(data["title"].upper(), WHITE), ""]
    board = data.get("keyboard")
    if board:
        text = board["text"]
        out += [paint("Password", DIM), "", "  " + paint(text, CYAN) + paint("▌", YELLOW), "",
                paint(f"{len(text)} characters", DIM), "", ""]
        out += [paint("Volume: choose a key    Power: type it", DIM), ""]
        out += ["  " + board_strip(board), "", ""]
        out += [paint("Power, held: jump to  a · 0 · A · -+@ · Delete Join Cancel", DIM),
                paint("Volume up from a reaches Delete, Join and Cancel too.", DIM)]
    else:
        for i, (label, active) in enumerate(data["items"]):
            if i == data["cursor"]:
                out.append(paint("▌", YELLOW) + "\033[7m " + label.ljust(56) + " \033[0m")
            else:
                out.append("  " + (paint(label, WHITE) if active else paint(label, DIM)))
            out.append("")
    if data.get("note"):
        out += ["", paint(data["note"], YELLOW)]
    if not board:
        out += ["", "", paint("Volume: move   Power: choose   Power, held: close", DIM)]
    return out


def board_strip(board):
    from_keys = board_keys()
    at = board["at"]
    parts = []
    for step in range(-CHARS_SHOWN, CHARS_SHOWN + 1):
        key = from_keys[(at + step) % len(from_keys)]
        shown = "[space]" if key == " " else key
        if step == 0:
            parts.append(paint("▌", YELLOW) + "\033[7m " + shown + " \033[0m")
        else:
            parts.append(paint(shown, WHITE if len(key) == 1 else DIM))
    return " ".join(parts)


def board_keys():
    chars = ("abcdefghijklmnopqrstuvwxyz" "0123456789" "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
             "-_.@!#$%&*+=?/:;,'\"()[]{}<>~^|\\` ")
    return list(chars) + ["[Delete]", "[Join]", "[Cancel]"]     # the same as in screen-button


def main():
    sys.stdout.write("\033[?25l")
    seen = None
    gone = 0
    while True:
        try:
            stamp = os.stat(STATE).st_mtime_ns
            gone = 0
        except OSError:
            gone += 1
            if gone > 20:
                return
            time.sleep(0.1)
            continue
        if stamp != seen:
            seen = stamp
            try:
                with open(STATE) as f:
                    data = json.load(f)
            except (OSError, ValueError):
                continue
            rows = os.get_terminal_size().lines
            sys.stdout.write("\033[H" + "\r\n".join(f"\033[K  {line}" for line in screen(data)[:rows]) + "\033[J")
            sys.stdout.flush()
        time.sleep(0.05)


main()
