package main

import (
	"bufio"
	"fmt"
	"net"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Serial because execute writes stdout.
func TestControlWire(t *testing.T) {
	for _, tc := range []struct{ op, response, fail string }{
		{"status", `{"ok":true,"port":{"held":true},"future":17}`, ""},
		{"ports", `{"ok":true,"ports":[{"generation":9007199254740993}]}`, ""},
		{"status", `{"ok":false,"error":"denied"}`, "controller rejected status: denied"},
		{"reserve", `{"ok":true,"epoch":"e"}`, "incomplete lease"},
		{"reserve", `{"ok":true,"generation":1}`, "incomplete lease"},
	} {
		t.Run(tc.op, func(t *testing.T) {
			path := filepath.Join(t.TempDir(), "s")
			ln, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
			if err != nil {
				t.Fatal(err)
			}
			defer ln.Close()
			deadline := time.Now().Add(4 * time.Second)
			if err = ln.SetDeadline(deadline); err != nil {
				t.Fatal(err)
			}
			done := make(chan error, 1)
			go func() {
				c, e := ln.AcceptUnix()
				if e != nil {
					done <- e
					return
				}
				defer c.Close()
				if e = c.SetDeadline(deadline); e != nil {
					done <- e
					return
				}
				line, e := bufio.NewReader(c).ReadString('\n')
				want := `{"op":"` + tc.op + `"}`
				if tc.op == "reserve" {
					want = `{"op":"reserve","actor":"approved-agent"}`
				}
				if e == nil && line != want+"\n" {
					e = fmt.Errorf("request %q, want %s", line, want)
				}
				if e == nil {
					_, e = fmt.Fprintln(c, tc.response)
				}
				done <- e
			}()
			file, err := os.CreateTemp(t.TempDir(), "out")
			if err != nil {
				t.Fatal(err)
			}
			defer file.Close()
			old := os.Stdout
			os.Stdout = file
			defer func() { os.Stdout = old }()
			got := execute(path, []string{tc.op})
			os.Stdout = old
			if e := <-done; e != nil {
				t.Fatal(e)
			}
			if (got == nil) != (tc.fail == "") || got != nil && !strings.Contains(got.Error(), tc.fail) {
				t.Fatalf("error %v, want %q", got, tc.fail)
			}
			b, err := os.ReadFile(file.Name())
			if err != nil || string(b) != tc.response+"\n" {
				t.Fatalf("wire %q err %v", b, err)
			}
		})
	}
}
