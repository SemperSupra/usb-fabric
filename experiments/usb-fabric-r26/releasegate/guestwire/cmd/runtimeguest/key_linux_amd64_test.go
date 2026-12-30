package main

import "testing"

func TestCrashKeyObservation(t *testing.T) {
	var bits [keyBytes]byte
	if released(bits, keyBytes) != nil || released(bits, 0) == nil || released(bits, keyBytes-1) == nil {
		t.Fatal("require a complete observation")
	}
	bits[3] = 0x40
	if released(bits, keyBytes) == nil {
		t.Fatal("pressed KEY_A accepted")
	}
	bits[3] = 0x20
	if released(bits, keyBytes) != nil {
		t.Fatal("neighbor key confused with KEY_A")
	}
	if checkCrashKey(^uintptr(0)) == nil {
		t.Fatal("failed ioctl accepted")
	}
}
