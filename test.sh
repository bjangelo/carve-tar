#!/bin/bash

DIR=$(dirname "${BASH_SOURCE[0]}")

find "$DIR/test-data" -mindepth 1 -maxdepth 1 -type d | while read -r d; do
	TEST=$(basename "$d")
	rm -rf "$TEST"
	./carve-tar.py --extract "$d/$TEST.tar"
	md5sum -c "$d"/checksum.txt
	rm -rf "$TEST"
done
