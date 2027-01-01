package heldledger

import (
	"bytes"
	"errors"
	"os"
	"path/filepath"
	"testing"
)

func TestNativeInstallPreservesExisting(t *testing.T) {
	for _, raw := range []string{
		`{"version":1,"sequence":0,"held":false}`,
		`{"version":1,"sequence":2,"held":false}`,
		`{"version":2,"held":true}`, "", "{",
	} {
		s, pub, _, id, _ := nativeBoundFixture(t)
		if err := os.WriteFile(s.Path, []byte(raw), 0600); err != nil {
			t.Fatal(err)
		}
		before, err := os.Stat(s.Path)
		if err != nil {
			t.Fatal(err)
		}
		for _, seq := range []uint64{0, 2} {
			id.Scope.ReleaseSequence = seq + 1
			if _, err := s.PersistNativeBoundHeld(seq, id, pub); !errors.Is(err, ErrConflict) {
				t.Fatal("expected install conflict", err)
			}
		}
		after, err := os.Stat(s.Path)
		if err != nil || !os.SameFile(before, after) {
			t.Fatal("replaced existing journal")
		}
		if got, err := os.ReadFile(s.Path); err != nil || string(got) != raw {
			t.Fatal("changed existing journal")
		}
	}
	s, pub, _, id, _ := nativeBoundFixture(t)
	if err := os.Symlink("missing", s.Path); err != nil {
		t.Fatal(err)
	}
	if _, err := s.PersistNativeBoundHeld(0, id, pub); !errors.Is(err, ErrConflict) {
		t.Fatal("dangling link accepted", err)
	}
	if target, err := os.Readlink(s.Path); err != nil || target != "missing" {
		t.Fatal("changed symlink")
	}
}

func TestNativeInstallContention(t *testing.T) {
	s, pub, _, id, pin := nativeBoundFixture(t)
	start := make(chan struct{})
	results := make(chan error, 8)
	for i := 0; i < cap(results); i++ {
		go func() {
			<-start
			_, err := s.PersistNativeBoundHeld(0, id, pub)
			results <- err
		}()
	}
	close(start)
	wins := 0
	for i := 0; i < cap(results); i++ {
		if err := <-results; err == nil {
			wins++
		} else if !errors.Is(err, ErrConflict) {
			t.Fatal(err)
		}
	}
	r, _, err := s.ReadNativeBoundHeld(pin, pub)
	if wins != 1 || err != nil || !r.Held || r.Sequence != 1 {
		t.Fatal("expected one durable HELD winner", wins, err)
	}
	before, err := os.ReadFile(s.Path)
	if err != nil {
		t.Fatal(err)
	}
	r.Identity.Scope.DeviceID = "late"
	if err := s.createNativeJournal(r); !errors.Is(err, ErrConflict) {
		t.Fatal("publication replaced winner", err)
	}
	if after, err := os.ReadFile(s.Path); err != nil || !bytes.Equal(before, after) {
		t.Fatal("winner changed")
	}
	if entries, err := os.ReadDir(filepath.Dir(s.Path)); err != nil || len(entries) != 1 {
		t.Fatal("temporary files remain", err)
	}
}
