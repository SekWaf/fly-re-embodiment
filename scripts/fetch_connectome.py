#!/usr/bin/env python3
"""Fetch the pinned real FlyWire v783 dataset into the external cache."""

import argparse

from fly_reembodiment.brain.data import fetch_connectome

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", default=None)
    args = parser.parse_args()
    print(fetch_connectome(args.destination))
