package heldledger

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// The reader gets only the public pin and the expected record digest.
// It has no in-memory state from the writer and never grants readmission.
func TestReopenNativeHeld(t *testing.T) {
	if os.Getenv("USB_TEST_REOPEN_CHILD") == "1" {
		var fixture struct {
			Pin    NativeLaunchPin
			Public ed25519.PublicKey
			Digest string
		}
		if err := json.NewDecoder(os.Stdin).Decode(&fixture); err != nil {
			t.Fatal(err)
		}
		relative := Store{Path: "held.json"}
		if _, _, err := relative.ReadNativeBoundHeld(fixture.Pin, fixture.Public); err == nil {
			t.Fatal("relative journal path accepted")
		}
		path, err := filepath.Abs(relative.Path)
		if err != nil {
			t.Fatal(err)
		}
		store := Store{Path: path}
		foreign := fixture.Pin
		foreign.LaunchDigest = strings.Repeat("a", 64)
		if _, _, err := store.ReadNativeBoundHeld(foreign, fixture.Public); err == nil {
			t.Fatal("foreign launch accepted")
		}
		if _, err := store.Read(); err == nil {
			t.Fatal("legacy reader accepted bound record")
		}
		record, binding, err := store.ReadNativeBoundHeld(fixture.Pin, fixture.Public)
		if err != nil || !record.Held || record.Sequence != 1 || record.Version != 3 ||
			hex.EncodeToString(binding.HeldDigest[:]) != fixture.Digest {
			t.Fatalf("reopened record mismatch: %v", err)
		}
		t.Log("FRESH_PROCESS_HELD_PRESERVED")
		return
	}
	store, pub, _, id, pin := nativeBoundFixture(t)
	if _, err := store.PersistNativeBoundHeld(0, id, pub); err != nil {
		t.Fatal(err)
	}
	before, err := os.ReadFile(store.Path)
	if err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256(before)
	input, err := json.Marshal(map[string]any{
		"Pin": pin, "Public": pub, "Digest": hex.EncodeToString(digest[:]),
	})
	if err != nil {
		t.Fatal(err)
	}
	exe, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, exe, "-test.run=^TestReopenNativeHeld$", "-test.v")
	cmd.Dir = filepath.Dir(store.Path)
	cmd.Env = append(os.Environ(), "USB_TEST_REOPEN_CHILD=1")
	cmd.Stdin = bytes.NewReader(input)
	output, err := cmd.CombinedOutput()
	if err != nil || !bytes.Contains(output, []byte("FRESH_PROCESS_HELD_PRESERVED")) {
		t.Fatalf("child: %v %s", err, output)
	}
	after, err := os.ReadFile(store.Path)
	if err != nil || !bytes.Equal(before, after) {
		t.Fatal("reader changed the durable fixture")
	}
}
