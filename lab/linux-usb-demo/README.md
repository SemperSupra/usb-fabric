# Linux guest dual-HID evaluation

Reproduce on Ubuntu 24.04 using the public distro packages:

```sh
sudo apt-get update
sudo apt-get install -y --no-install-recommends linux-image-generic qemu-system-x86 busybox-static cpio gcc libc6-dev kmod zstd xz-utils
bash lab/linux-usb-demo/build.sh ./linux-demo-build
python3 -I lab/linux-usb-demo/run.py ./linux-demo-build ./linux-demo-evidence
(cd linux-demo-evidence && sha256sum -c SHA256SUMS)
```

The local build creates a Linux kernel/initramfs boot workset with a tiny guest evdev observer. QEMU TCG boots the kernel, guest sysfs identifies both virtual USB devices and confirms their usbhid interface drivers, and host QMP injects KEY_A down/up. The guest must independently observe the ordered events. The harness saves the actual guest VGA framebuffer and runtime receipt. No networking, external devices or private credentials. Only observations and screenshot are uploaded; rebuild locally using distribution packages rather than redistributing upstream binaries. This is a native-device evaluation, not USB/IP, protected guest enrollment, production authorization or physical USB qualification.
After the ordered keyboard events, the guest opens the USB tablet evdev node and checks its name and USB identity. The host requests (8192, 24576) then (24576, 8192), waiting for each guest acknowledgment. Both axes must match within each SYN_REPORT. A dropped report or a wrong position fails the evaluation. See guest-observations.txt for measured coordinates. This covers absolute movement only. Buttons and relative mouse input remain untested.
