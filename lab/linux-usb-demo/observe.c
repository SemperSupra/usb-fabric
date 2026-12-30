/* Read real Linux input_event records; no synthetic guest events. */
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <stdio.h>
#include <unistd.h>

#include <sys/ioctl.h>
#include <string.h>

static int tablet_motion(const char *path) {
    int fd = open(path, O_RDONLY | O_NONBLOCK);
    char name[256] = {0};
    struct input_id id;
    if (fd < 0 || ioctl(fd, EVIOCGNAME(sizeof(name)), name) < 0 ||
        !strstr(name, "QEMU USB Tablet") || ioctl(fd, EVIOCGID, &id) < 0 ||
        id.bustype != BUS_USB || id.vendor != 0x0627 || id.product != 1) return 5;
    puts("GUEST_TABLET_READY");
    const int targets[][2] = {{8192, 24576}, {24576, 8192}};
    int step = 0, x = -1, y = -1;
    for (int i = 0; i < 128; ++i) {
        struct pollfd p = {.fd = fd, .events = POLLIN};
        if (poll(&p, 1, 1000) <= 0) continue;
        struct input_event e;
        if (read(fd, &e, sizeof(e)) != sizeof(e)) return 6;
        if (e.type == EV_ABS && e.code == ABS_X) x = e.value;
        if (e.type == EV_ABS && e.code == ABS_Y) y = e.value;
        if (e.type != EV_SYN) continue;
        if (e.code == SYN_DROPPED) return 7;
        if (e.code != SYN_REPORT) continue;
        printf("GUEST_TABLET_SAMPLE=%d,%d\n", x, y);
        if (x != targets[step][0] || y != targets[step][1]) return 8;
        printf("GUEST_TABLET_POSITION_%d=PASS\n", ++step);
        if (step == 2) { close(fd); return 0; }
        x = y = -1;
    }
    return 9;
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    int fd = open(argv[1], O_RDONLY | O_NONBLOCK);
    if (fd < 0) return 3;
    setvbuf(stdout, NULL, _IONBF, 0);
    puts("GUEST_EVDEV_READY");
    int down = 0;
    for (int i = 0; i < 100; ++i) {
        struct pollfd p = {.fd = fd, .events = POLLIN};
        int n = poll(&p, 1, 1000);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) continue;
        struct input_event e;
        ssize_t got = read(fd, &e, sizeof(e));
        if (got != sizeof(e)) continue;
        if (e.type != EV_KEY || e.code != KEY_A) continue;
        if (e.value == 1 && !down) {
            puts("GUEST_EVDEV_KEY_A_DOWN=PASS");
            down = 1;
        } else if (e.value == 0 && down) {
            puts("GUEST_EVDEV_KEY_A_UP=PASS");
            close(fd);
            return tablet_motion(argv[2]);
        }
    }
    close(fd);
    puts("GUEST_EVDEV_TIMEOUT");
    return 4;
}
