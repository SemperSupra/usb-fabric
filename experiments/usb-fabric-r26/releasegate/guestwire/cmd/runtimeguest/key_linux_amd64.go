package main

import (
	"errors"
	"syscall"
	"unsafe"
)

// Linux amd64 input.h: EVIOCGKEY(KEY_CNT / 8). The disposable guest
// watches only KEY_A on its already-open virtual keyboard descriptor.
const keyBytes = 96

func released(bits [keyBytes]byte, n uintptr) error {
	const keyA = 30
	if n != keyBytes {
		return errors.New("incomplete evdev state")
	}
	if bits[keyA/8]&(1<<(keyA%8)) != 0 {
		return errors.New("guest KEY_A still pressed")
	}
	return nil
}

func init() {
	checkCrashKey = func(fd uintptr) error {
		var bits [keyBytes]byte
		n, _, errno := syscall.Syscall(syscall.SYS_IOCTL, fd, 0x80604518, uintptr(unsafe.Pointer(&bits[0])))
		if errno != 0 {
			return errno
		}
		return released(bits, n)
	}
}
