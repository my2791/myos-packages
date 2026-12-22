# tinyx, installed as an app: startx runs Xfbdev and, once the server
# says it is ready, the client tinyx_smoke, which checks the screen's size,
# paints the framebuffer red through a window, puts a green MIT-SHM image
# on it and reads it back, and gets the Shift+A the host types through the
# QEMU monitor (tinyx_smoke.c); when the client exits, startx stops the
# server and the console has its screen back.
tinyx_run() {
	: > /tmp/tinyx.out
	run-myos tinyx:startx /bin/etc/tinyx_smoke >> /tmp/tinyx.out 2>&1 &
	spid=$!
	i=0
	while [ $i -lt 60 ] && ! grep -q -e ready -e "FAIL ]" -e "startx:" /tmp/tinyx.out 2>/dev/null; do
		sleep 1
		i=$((i + 1))
	done
	grep -q ready /tmp/tinyx.out && echo "HOST c-smokes sendkey shift-a" >&3
	# startx returns when the client is done and the server stopped.
	i=0
	while [ $i -lt 60 ] && grep -q " graphics$" /dev/fb/ctl; do
		sleep 1
		i=$((i + 1))
	done
	grep -q " graphics$" /dev/fb/ctl && kill $spid
	wait $spid
	rc=$?
	cat /tmp/tinyx.out
	[ $rc = 0 ] || { echo "startx: exit $rc"; return 1; }
	contains "[ OK ] tinyx shm" /tmp/tinyx.out || return 1
	contains "[ OK ] tinyx" /tmp/tinyx.out || return 1
	# The server's exit closed /dev/fb/ctl: the console has the screen back.
	grep -q " text$" /dev/fb/ctl
}
t -t x11 tinyx tinyx_run

# An Alpine X client (xdpyinfo) on the native X server (the
# tinyx package, installed as an app): it reaches Xfbdev's
# /tmp/.X11-unix/X0 over AF_UNIX and describes the display. The server
# takes the screen (/dev/fb/ctl says graphics) before it answers clients;
# xdpyinfo gives up at once while it does not answer yet, so it is run
# again, each run killed after 30 s.
lx_x11() {
	linux_loaded || insmod /lib/modules/linux || return 1
	r=/tmp/alpine-x11
	run-myos get-alpine -n -r "$r" xdpyinfo || return 1
	run-myos tinyx:Xfbdev :0 -br > $OUT/lx-x11-server.log 2>&1 &
	xpid=$!
	i=0
	while [ $i -lt 60 ] && ! grep -q " graphics$" /dev/fb/ctl; do
		sleep 1
		i=$((i + 1))
	done
	ok=0
	try=0
	while [ $ok = 0 ] && [ $try -lt 5 ]; do
		DISPLAY=:0 linux --root $r xdpyinfo > $OUT/lx-x11.out 2>&1 &
		cpid=$!
		j=0
		while [ $j -lt 30 ] && kill -0 $cpid 2>/dev/null; do
			sleep 1
			j=$((j + 1))
		done
		kill $cpid 2>/dev/null
		wait $cpid 2>/dev/null
		grep -q "^name of display:" $OUT/lx-x11.out && ok=1
		try=$((try + 1))
	done
	kill $xpid 2>/dev/null
	i=0
	while [ $i -lt 10 ] && kill -0 $xpid 2>/dev/null; do
		sleep 1
		i=$((i + 1))
	done
	kill -9 $xpid 2>/dev/null
	wait $xpid 2>/dev/null
	[ $ok = 1 ] && return 0
	echo "after $try tries:"
	head -20 $OUT/lx-x11.out
	cat $OUT/lx-x11-server.log
	return 1
}
t -t linux,net,get-alpine alpine_x11 lx_x11
