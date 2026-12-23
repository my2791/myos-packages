# get-alpine, installed as an app (the full list, which has the network and
# the Linux layer loaded): it bootstraps a root given with -r (apk-tools and
# what it needs, fetched and checked natively, recorded in ROOT/.get-alpine)
# and has apk, under the layer, install jq with its dependencies: apk's
# database lists them all, the bootstrap included, and busybox's trigger
# ran (the applet links). Then netpbm natively (-n), whose package metadata
# is long. Running what it installed is the Linux layer's test (lx_alpine in
# user/tests/kernel.sh).
get_alpine_fetch() {
	linux_loaded || insmod /lib/modules/linux || return 1
	r=/tmp/get-alpine-test
	# apk's lines go to the console (fd 3): the host ends a boot that is
	# silent for 600 s, and this install takes minutes under emulation.
	run-myos get-alpine -r $r jq >&3 2>&1 || return 1
	for p in apk-tools; do
		[ -s $r/.get-alpine/pkgs/$p ] || { echo "no record of $p"; ls -a $r $r/.get-alpine; return 1; }
	done
	for p in apk-tools busybox musl oniguruma jq; do
		grep -q "^P:$p\$" $r/lib/apk/db/installed || { echo "apk does not have $p"; grep '^P:' $r/lib/apk/db/installed; return 1; }
	done
	grep -q '^jq$' $r/etc/apk/world || { echo "jq not in world"; cat $r/etc/apk/world; return 1; }
	[ -x $r/usr/bin/jq ] && ls $r/lib/ld-musl-*.so.1 > /dev/null || { ls -R $r | head -40; return 1; }
	[ -L $r/bin/ls ] || { echo "no busybox links"; ls -la $r/bin | head; return 1; }
	# Every root gets the CAs, for a TLS client's default trust store.
	[ -s $r/etc/ssl/certs/ca-certificates.crt ] || { ls -R $r/etc; return 1; }
	# Installed packages are skipped: nothing is fetched or unpacked again.
	run-myos get-alpine -r $r jq > /tmp/get-alpine-again.out 2>&1 || return 1
	cat /tmp/get-alpine-again.out
	! grep -q -e '^get-alpine: bootstrapping' -e 'Installing' /tmp/get-alpine-again.out || return 1
	# fontconfig without a font gets the hint (a GTK program dies without
	# one), a font ends it.
	run-myos get-alpine -r $r fontconfig > /tmp/get-alpine-fc.out 2>&1 || { cat /tmp/get-alpine-fc.out; return 1; }
	grep -q '^get-alpine: no fonts in' /tmp/get-alpine-fc.out || { cat /tmp/get-alpine-fc.out; return 1; }
	run-myos get-alpine -r $r font-dejavu > /tmp/get-alpine-fc.out 2>&1 || { cat /tmp/get-alpine-fc.out; return 1; }
	! grep -q '^get-alpine: no fonts in' /tmp/get-alpine-fc.out || { cat /tmp/get-alpine-fc.out; return 1; }
	# The native unpack (-n, what alpine-disk.sh does on the host) of a
	# package whose .PKGINFO runs past 8 KiB (netpbm: a line for each of the
	# 370 programs it provides), with its datahash on the last line.
	run-myos get-alpine -n -r $r netpbm || return 1
	[ -s $r/.get-alpine/pkgs/netpbm ] && [ -x $r/usr/bin/anytopnm ] || { ls -a $r/.get-alpine/pkgs; return 1; }
	# linux --root bound /dev, /proc and /net into the root for apk, and the
	# binds stay: rm must not go through them (it emptied /dev/shm once, and
	# the shared-memory tests after it failed).
	for f in $r/* $r/.[!.]*; do
		case ${f##*/} in dev | proc | net) ;; *) rm -rf "$f" ;; esac
	done
}
t -t net,heavy,linux,alpine get_alpine get_alpine_fetch

# get-alpine (a package, installed by the full list like the others): it
# bootstraps apk in the default root, /data/alpine on the boot disk's data
# partition (mounted at /data), and apk installs jq there. Run chrooted in
# that root, jq counts the binds of /dev, /proc and /net into the root it
# sees in /proc/mounts (3, doubled).
lx_alpine() {
	linux_loaded || insmod /lib/modules/linux || return 1
	grep -q ' /data ' /proc/mounts || { echo "no /data"; return 1; }
	run-myos get-alpine jq || return 1
	grep -q '^P:jq$' /data/alpine/lib/apk/db/installed || { ls -a /data/alpine; cat /data/alpine/etc/apk/world; return 1; }
	out=$(linux --root /data/alpine jq -Rrn '[inputs|select(test("/data/alpine/"))]|"ALPINE-JQ \(length*2)"' /proc/mounts)
	echo "$out"
	[ "$out" = "ALPINE-JQ 6" ]
}
t -t linux,net,get-alpine alpine_jq lx_alpine
