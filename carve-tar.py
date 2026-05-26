#!/usr/bin/python3

import argparse
import datetime
import os
import sys
import tarfile


class OpenFile:
    def __init__(self, name, size):
        self.f = open(name, "wb")
        self.n = size

    def write(self, data):
        n = len(data)
        if n > self.n:
            n = self.n
        self.f.write(data[:n])
        self.n -= n

    def done(self):
        return self.n == 0

    def close(self):
        return self.f.close()


def get_modes(info):
    s = ""

    if info.type == tarfile.REGTYPE or info.type == tarfile.AREGTYPE:
        s += "-"
    elif info.type == tarfile.LNKTYPE:
        s += "l"
    elif info.type == tarfile.SYMTYPE:
        s += "s"
    elif info.type == tarfile.CHRTYPE:
        s += "c"
    elif info.type == tarfile.BLKTYPE:
        s += "b"
    elif info.type == tarfile.DIRTYPE:
        s += "d"
    elif info.type == tarfile.FIFOTYPE:
        s += "p"
    else:
        s += "?"

    # Owner
    if info.mode & 0o400:
        s += "r"
    else:
        s += "-"
    if info.mode & 0o200:
        s += "w"
    else:
        s += "-"
    if info.mode & 0o100:
        s += "x"
    else:
        s += "-"

    # Group
    if info.mode & 0o040:
        s += "r"
    else:
        s += "-"
    if info.mode & 0o020:
        s += "w"
    else:
        s += "-"
    if info.mode & 0o010:
        s += "x"
    else:
        s += "-"

    # Other
    if info.mode & 0o004:
        s += "r"
    else:
        s += "-"
    if info.mode & 0o002:
        s += "w"
    else:
        s += "-"
    if info.mode & 0o001:
        s += "x"
    else:
        s += "-"

    return s


parser = argparse.ArgumentParser(
    description="carve files from tar archive",
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
)

parser.add_argument("--verbose", action="store_true", help="enable verbose output")
parser.add_argument("--errors", action="store_true", help="output tar header errors")
parser.add_argument("--offsets", action="store_true", help="output tar header offsets")
parser.add_argument("--path", default=os.getcwd(), help="output directory")
parser.add_argument(
    "--attrs",
    action=argparse.BooleanOptionalAction,
    default=True,
    help="set output mtime and mode",
)
parser.add_argument(
    "-t", "--list", action="store_true", help="list contents of archive"
)
parser.add_argument(
    "-x", "--extract", action="store_true", help="extract files from archive"
)
parser.add_argument("file", nargs="?", help="path to file")

args = parser.parse_args()

if not args.list and not args.extract:
    print("Option '--list' or '--extract' required.", file=sys.stderr)
    print(f"Try '{sys.argv[0]} --help' for more information.", file=sys.stderr)
    sys.exit(2)

if args.list and args.extract:
    print(
        "You may not specify more than one '--list' or '--extract' option.",
        file=sys.stderr,
    )
    print(f"Try '{sys.argv[0]} --help' for more information.", file=sys.stderr)
    sys.exit(2)

if args.file and args.file != "-":
    f = open(args.file, "rb")
else:
    f = sys.stdin.buffer

open_files = []

while True:
    data = f.read(tarfile.BLOCKSIZE)

    if not args.list:
        for of in open_files[:]:
            of.write(data)
            if of.done():
                of.close()
                open_files.remove(of)

    if len(data) != tarfile.BLOCKSIZE:
        break

    try:
        info = tarfile.TarInfo.frombuf(data, "utf-8", "strict")
    except (tarfile.HeaderError, UnicodeDecodeError) as e:
        if args.errors:
            print(f"Invalid tar header at {f.tell() - tarfile.BLOCKSIZE}: {e}")
        continue
    except Exception as e:
        print(f"Unexpected error at {f.tell() - tarfile.BLOCKSIZE}", file=sys.stderr)
        raise e

    if not info.name:
        if args.errors:
            print(f"Invalid tar header name at {f.tell() - tarfile.BLOCKSIZE}")
        continue

    if args.offsets:
        print(f"Valid tar header at {f.tell() - tarfile.BLOCKSIZE}")

    name = info.name.lstrip("/")

    if args.list:
        if args.verbose:
            modes = get_modes(info)

            size = str(info.size)
            uid = str(info.uid)
            gid = str(info.gid)

            width = 19
            pad = len(uid) + 1 + len(gid) + 1 + len(size)
            if pad > width:
                width = pad

            mtime = datetime.datetime.fromtimestamp(info.mtime, datetime.UTC)

            print(
                f"{modes} {uid}/{gid} {info.size: >{width - pad + len(size)}} {mtime} {name}"
            )
        else:
            print(name)
    else:
        if args.verbose:
            print(name)

        output = os.path.join(args.path, name)

        os.makedirs(os.path.dirname(output), mode=0o755, exist_ok=True)

        if info.type == tarfile.CHRTYPE:
            print(f"Skipping character device {output}", file=sys.stderr)
            continue
        elif info.type == tarfile.BLKTYPE:
            print(f"Skipping block device {output}", file=sys.stderr)
            continue
        elif info.type == tarfile.FIFOTYPE:
            print(f"Skipping fifo device {output}", file=sys.stderr)
            continue

        if info.type == tarfile.REGTYPE or info.type == tarfile.AREGTYPE:
            path = output
            n = 0

            while os.path.exists(path):
                path = f"{output}-carve-tar-{n}"
                n += 1

            open_files.append(OpenFile(path, info.size))
        elif info.type == tarfile.LNKTYPE:
            os.link(os.path.join(args.path, info.linkname), output)
        elif info.type == tarfile.SYMTYPE:
            os.symlink(info.linkname, output)
        elif info.type == tarfile.DIRTYPE:
            os.makedirs(output, mode=0o755, exist_ok=True)
        else:
            print(f"Skipping unknown device {output}", file=sys.stderr)
            continue

        if args.attrs:
            if info.type != tarfile.SYMTYPE:
                os.chmod(output, info.mode, follow_symlinks=False)
            os.utime(output, (info.mtime, info.mtime), follow_symlinks=False)

for of in open_files:
    of.close()
