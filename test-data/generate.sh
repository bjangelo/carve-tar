#!/bin/bash -e

DIR=$(dirname "${BASH_SOURCE[0]}")

generate_valid-tar()
{
	(
		rm -rf "$DIR/valid-tar";
		mkdir "$DIR/valid-tar";
		cd "$DIR/valid-tar";

		mkdir valid-tar;

		dd if=/dev/urandom of=valid-tar/a.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=valid-tar/b.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=valid-tar/c.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=valid-tar/d.bin bs=512 count=8 status=none;

		md5sum valid-tar/* > checksum.txt;
		
		tar cf valid-tar.tar valid-tar;

		rm -rf valid-tar;
	)
}

generate_corrupt-header()
{
	(
		rm -rf "$DIR/corrupt-header";
		mkdir "$DIR/corrupt-header";
		cd "$DIR/corrupt-header";

		mkdir corrupt-header;

		dd if=/dev/urandom of=corrupt-header/a.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=corrupt-header/b.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=corrupt-header/c.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=corrupt-header/d.bin bs=512 count=8 status=none;

		md5sum corrupt-header/a.bin \
		       corrupt-header/b.bin \
		       corrupt-header/d.bin > checksum.txt;
		
		tar cf tmp.tar corrupt-header;

		# 1 - corrupt-header/ header
		# 1 - corrupt-header/a.bin header
		# 8 - corrupt-header/a.bin data
		# 1 - corrupt-header/b.bin header
		# 8 - corrupt-header/b.bin data
		dd if=tmp.tar of=corrupt-header.tar bs=512 count=$((1 + 1 + 8 + 1 + 8)) status=none;
		dd if=/dev/urandom bs=512 count=1 status=none >> corrupt-header.tar;
		# 1 - corrupt-header/ header
		# 1 - corrupt-header/a.bin header
		# 8 - corrupt-header/a.bin data
		# 1 - corrupt-header/b.bin header
		# 8 - corrupt-header/b.bin data
		# 1 - corrupt-header/c.bin header
		dd if=tmp.tar bs=512 skip=$((1 + 1 + 8 + 1 + 8 + 1)) status=none >> corrupt-header.tar;

		rm tmp.tar;

		rm -rf corrupt-header;
	)
}

generate_duplicate-files()
{
	(
		rm -rf "$DIR/duplicate-files";
		mkdir "$DIR/duplicate-files";
		cd "$DIR/duplicate-files";

		mkdir duplicate-files;

		dd if=/dev/urandom of=duplicate-files/a.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/b.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/c.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/d.bin bs=512 count=8 status=none;

		md5sum duplicate-files/* > checksum.txt;
		
		tar cf duplicate-files.tar duplicate-files;

		rm -rf duplicate-files;
		mkdir duplicate-files;

		dd if=/dev/urandom of=duplicate-files/a.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/b.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/c.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=duplicate-files/d.bin bs=512 count=8 status=none;

		md5sum duplicate-files/* | sed 's|$|-carve-tar-0|' >> checksum.txt;
		
		tar cf - duplicate-files >> duplicate-files.tar;

		rm -rf duplicate-files;
	)
}

generate_overlapping-files()
{
	(
		rm -rf "$DIR/overlapping-files";
		mkdir "$DIR/overlapping-files";
		cd "$DIR/overlapping-files";

		mkdir overlapping-files;

		dd if=/dev/urandom of=overlapping-files/b.bin bs=512 count=8 status=none;
		dd if=/dev/urandom of=overlapping-files/c.bin bs=512 count=8 status=none;

		tar cf tmp.tar overlapping-files;

		md5sum tmp.tar | sed 's|tmp.tar|overlapping-files/a.bin|' > checksum.txt;
		md5sum overlapping-files/* >> checksum.txt;
		
		rm -rf overlapping-files;
		mkdir overlapping-files;

		SIZE=$(stat --printf="%s" tmp.tar);
		dd if=/dev/urandom of=overlapping-files/a.bin bs=512 count=$((SIZE / 512)) status=none;
		dd if=/dev/urandom of=overlapping-files/d.bin bs=512 count=8 status=none;

		md5sum overlapping-files/d.bin >> checksum.txt;
		
		tar cf overlapping-files.tar overlapping-files;

		# 1 - corrupt-header/ header
		# 1 - corrupt-header/a.bin header
		dd if=tmp.tar of=overlapping-files.tar conv=notrunc bs=512 seek=$((1 + 1)) status=none;

		rm tmp.tar;
		rm -rf overlapping-files;
	)
}

generate_all()
{
	find "$DIR" -mindepth 1 -maxdepth 1 -type d | while read -r d; do
		NAME=$(basename "$d")
		"generate_$NAME"
	done
}

NAME=$1

if [ -n "$NAME" ]; then
	"generate_$NAME"
else
	generate_all
fi
