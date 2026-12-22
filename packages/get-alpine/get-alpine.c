/*
 * get-alpine [-r ROOT] [-u] [-n] [PACKAGE...]
 *
 * Install Alpine Linux packages, with their run-time dependencies, into a
 * Linux root (default /data/alpine with the boot disk's data partition
 * mounted at /data, else /tmp/alpine), to run them with
 *     linux --root ROOT PROGRAM [ARG...]
 * Part of the optional Linux compatibility layer (docs/linux-compat.md):
 * nothing from Alpine is in the image, everything is fetched at run time.
 *
 * Alpine's own package manager does the installing: a root is bootstrapped
 * with apk-tools and what it needs to run (the `base` set below), fetched,
 * checked and unpacked here, then
 *     linux --root ROOT apk add --initdb BASE... PACKAGE...
 * installs the packages asked for under the Linux layer: apk resolves the
 * dependencies, checks the repository signatures (alpine-keys) and the
 * packages, runs their install scripts and triggers, and records them in
 * its database (ROOT/lib/apk/db, ROOT/etc/apk/world), so `apk upgrade`,
 * `apk del` and the rest work on the root too. -u refreshes the indexes.
 * -n leaves apk out: the packages are fetched, checked and unpacked here,
 * without their scripts (what alpine-disk.sh does on the host, which has
 * no layer to run apk under).
 *
 */
#include "../../linux-compat/alpine.h"

/* What apk needs to run in the root: apk itself, the keys it checks the
 * repositories with, /bin/sh and the tools install scripts use, the users
 * and directories they expect, the CAs of every TLS client (what OpenSSL's
 * /etc/ssl/cert.pem points at; python3, curl or wget alone do not pull
 * them in). Their dependencies (musl, libapk, libcrypto3, ...) follow. */
static const char *const base[] = {"apk-tools", "alpine-keys", "busybox", "busybox-binsh", "alpine-baselayout",
                                   "ca-certificates-bundle"};
#define NBASE (sizeof base / sizeof base[0])

/* Alpine's packages depend on no font: a root with just a GTK program (a
 * browser) has fontconfig and nothing under /usr/share/fonts, and GTK, laying
 * its text out without one, asks X for a window wider than X allows and dies
 * with an X error (BadAlloc). Say so when the install is done. */
static void font_hint(void) {
    char path[PATH_MAX_GV];
    if (under_root(path, "usr/lib/libfontconfig.so.1") != 0 || access(path, F_OK) != 0) {
        return;
    }
    int any = 0;
    if (under_root(path, "usr/share/fonts") == 0) {
        DIR *d = opendir(path);
        if (d != NULL) {
            struct dirent *e;
            while (!any && (e = readdir(d)) != NULL) {
                any = strcmp(e->d_name, ".") != 0 && strcmp(e->d_name, "..") != 0;
            }
            closedir(d);
        }
    }
    if (!any) {
        say("no fonts in ", pkg_root,
            "/usr/share/fonts: a program that draws text (GTK, a browser) needs one: get-alpine font-dejavu");
    }
}

/* `linux --root ROOT apk add --initdb [-U] BASE... PACKAGE...`: apk's exit
 * status, 127 when it did not run. --initdb makes the database on the first
 * run and is nothing afterwards; the base set is in every `add`, so apk's
 * world lists it from the start and an already installed package costs
 * nothing. apk is quiet about progress: the console is a serial line as
 * often as not. */
static int run_apk(int update, int npkgs, char **pkgs) {
    char **args = calloc(10 + NBASE + (size_t)npkgs, sizeof *args);
    if (args == NULL) {
        return die("out of memory", NULL);
    }
    size_t n = 0;
    args[n++] = "linux";
    args[n++] = "--root";
    args[n++] = (char *)pkg_root;
    args[n++] = "apk";
    args[n++] = "add";
    args[n++] = "--initdb";
    args[n++] = "--no-progress";
    if (update) {
        args[n++] = "--update-cache";
    }
    for (size_t k = 0; k < NBASE; k++) {
        args[n++] = (char *)base[k];
    }
    for (int k = 0; k < npkgs; k++) {
        args[n++] = pkgs[k];
    }
    args[n] = NULL;
    pid_t pid = fork();
    if (pid < 0) {
        free(args);
        return die("cannot fork", NULL);
    }
    if (pid == 0) {
        execvp("linux", args);
        _exit(127);
    }
    free(args);
    int status = 0;
    if (waitpid(pid, &status, 0) != pid || !WIFEXITED(status)) {
        return die("apk did not finish", NULL);
    }
    if (WEXITSTATUS(status) == 127) {
        return die("cannot run the linux launcher: is the module loaded (insmod /lib/modules/linux)?", NULL);
    }
    return WEXITSTATUS(status);
}

int main(int argc, char **argv) {
    int update = 0, native = 0, i = 1;
    pkg_prog = "get-alpine";
    pkg_root = data_mounted() ? "/data/alpine" : "/tmp/alpine";
    for (; i < argc && argv[i][0] == '-'; i++) {
        if (strcmp(argv[i], "-r") == 0 && i + 1 < argc) {
            pkg_root = argv[++i];
        } else if (strcmp(argv[i], "-u") == 0) {
            update = 1;
        } else if (strcmp(argv[i], "-n") == 0) {
            native = 1;
        } else {
            break;
        }
    }
    if (native && i >= argc && !update) {
        fputs("usage: get-alpine [-r ROOT] [-u] [-n] [PACKAGE...]\n"
              "  Install Alpine Linux (" ALPINE_ARCH ") packages and their dependencies\n"
              "  into ROOT (default /data/alpine with /data mounted, else /tmp/alpine):\n"
              "  the root gets apk, which installs them (scripts included) and\n"
              "  everything later: linux --root ROOT apk add|del|upgrade ...\n"
              "  (no PACKAGE: just that); run them with: linux --root ROOT PROGRAM\n"
              "  -u  refresh the repository indexes\n"
              "  -n  no apk: fetch, check and unpack the packages here, without\n"
              "      their install scripts (the Linux layer need not be loaded)\n",
              stderr);
        return 2;
    }
    int bootstrapped;
    if (prepare_root(native, update, &bootstrapped) != 0) {
        return 1;
    }
    if (native) {
        if (install_native(argc - i, argv + i) != 0) {
            return 1;
        }
    } else {
        if (!bootstrapped) {
            say("bootstrapping apk in ", pkg_root, NULL);
            for (size_t k = 0; k < NBASE; k++) {
                if (install(base[k], 0) != 0) {
                    return 1;
                }
            }
        }
        if (run_apk(update, argc - i, argv + i) != 0) {
            return die("apk failed in ", pkg_root);
        }
    }
    font_hint();
    say("done; run with: linux --root ", pkg_root, " PROGRAM");
    return 0;
}
