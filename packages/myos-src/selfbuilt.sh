# The boot after self_kernel (packages/myos-src/test.sh): what runs is what
# that test built on myos and put in the booted slot. /boot/boot/self-built
# lists it, a sha256 and a path per line: the kernel and the initramfs as
# Limine loaded them, and files of that initramfs (a module, init).
booted_self_built() {
	[ -s /boot/boot/self-built ] || { echo "no /boot/boot/self-built"; return 1; }
	while read -r bs_sum bs_path; do
		bs_got=$(sha256sum "$bs_path" | cut -d' ' -f1)
		echo "$bs_path: $bs_got; built on myos: $bs_sum"
		[ "$bs_got" = "$bs_sum" ] || return 1
	done < /boot/boot/self-built
}
# And its http, the one program of them with C in it (LibreSSL, built there
# too), does what the system's did: a page over TLS (user/http/test.sh).
# The network of a boot that has only just logged in may not be up yet:
# http says so in what it prints, and exits 0 either way.
self_built_https() {
	for i in $(seq 10); do
		http https://github.com/robots.txt > $OUT/self-http.log 2>&1
		contains "[ OK ] https" $OUT/self-http.log && break
		sleep 3
	done
	tail -n 5 $OUT/self-http.log
	contains "User-agent" $OUT/self-http.log && contains "[ OK ] https" $OUT/self-http.log
}

# And its std programs, over the std built there, do what the system's
# did (user/std/test.sh): threads, locks and thread-locals; files.
self_built_std() {
	/bin/std/thread && /bin/std/fs
}

# And its ripgrep, a std program over the PCRE2 built there, has both
# engines (ports/ripgrep/test.sh): a backreference is PCRE2's alone.
self_built_rg() {
	printf 'foobar\nabab\nabcd\n' > /tmp/rgs
	out=$(/bin/coreutils/rg --no-config --no-mmap -P '(ab)\1' /tmp/rgs)
	n=$(/bin/coreutils/rg --no-config --no-mmap -c ab /tmp/rgs)
	echo "$out $n"
	rm -f /tmp/rgs
	[ "$out" = abab ] && [ "$n" = 2 ]
}

# And its mlibc, the dynamic linker and the shared libc: the tests' own
# dynamic program starts through them, loads an object and unloads it
# (user/c-mlibc/test.sh).
self_built_dl() {
	/bin/etc/mlibc/dl_smoke /bin/etc/mlibc/dl_plugin.so
}

t booted_self_built booted_self_built
t self_built_https self_built_https
t self_built_std self_built_std
t self_built_rg self_built_rg
t self_built_dl self_built_dl
