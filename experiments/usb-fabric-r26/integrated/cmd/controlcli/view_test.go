package main

import (
	"bufio"
	"flag"
	"fmt"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestPortView(t *testing.T) {
	for _, tc := range []struct {
		state                   string
		held, occupied, expired bool
		want                    string
	}{
		{"available", false, false, false, "available"},
		{"available", true, true, false, "held"},
		{"available", true, true, true, "held"},
		{"attached", false, true, false, "attached"},
		{"attached", false, true, true, "unknown"},
		{"available", false, true, false, "unknown"},
		{"reserved", false, true, false, "reserved"},
		{"quarantined", false, true, false, "quarantined"},
		{"verified", false, true, false, "unknown"},
	} {
		p := fmt.Sprintf(`{"protocol":"usb-fabric-r27/v1","id":"p","device":"keyboard","generation":9007199254740993,"state":%q,"held":%t,"occupied":%t}`, tc.state, tc.held, tc.occupied)
		status := fmt.Sprintf(`{"ok":true,"state":%q,"port":%s}`, tc.state, p)
		ports := `{"ok":true,"ports":[` + p + `]}`
		a, e := projectPort("status", []byte(status), tc.expired)
		b, f := projectPort("ports", []byte(ports), tc.expired)
		if e != nil || f != nil || a != b || a.State != tc.want || a.Held != tc.held || a.GuestProof != "unknown" || (a.Freshness == "stale") != tc.expired || a.Generation != "9007199254740993" {
			t.Fatalf("%+v => %+v %+v %v %v", tc, a, b, e, f)
		}
		for _, bad := range []string{strings.Replace(ports, "r27", "r99", 1), strings.Replace(ports, "held", "missing", 1), strings.Replace(ports, p, p+","+p, 1), strings.Replace(ports, "true", "false", 1), `{"ok":true}`, "{"} {
			if _, err := projectPort("ports", []byte(bad), false); err == nil {
				t.Fatalf("accepted %s", bad)
			}
		}
	}
	if err := executeView("", []string{"reserve"}, true); err == nil || !strings.Contains(err.Error(), "view requires") {
		t.Fatal(err)
	}
}

// Invoke the actual flag parser in a fresh process for each operation.
func TestViewCLI(t *testing.T) {
	if path := os.Getenv("USB_TEST_VIEW_SOCKET"); path != "" {
		flag.CommandLine = flag.NewFlagSet("controlcli", flag.ExitOnError)
		os.Args = []string{"controlcli", "--view", "--socket", path, "--op", os.Getenv("USB_TEST_VIEW_OP")}
		main()
		os.Exit(0)
	}
	for i, op := range []string{"status", "ports", "status"} {
		deny := i == 2
		t.Run(op, func(t *testing.T) {
			path := filepath.Join(t.TempDir(), "s")
			ln, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
			if err != nil {
				t.Fatal(err)
			}
			defer ln.Close()
			deadline := time.Now().Add(10 * time.Second)
			if err := ln.SetDeadline(deadline); err != nil {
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
				if e == nil && line != `{"op":"`+op+`"}`+"\n" {
					e = fmt.Errorf("unexpected request %q", line)
				}
				p := `{"protocol":"usb-fabric-r27/v1","id":"p","device":"keyboard","generation":7,"held":true,"occupied":true,"state":"available"}`
				if e == nil {
					if deny {
						_, e = fmt.Fprintln(c, `{"ok":false,"error":"denied"}`)
					} else if op == "status" {
						_, e = fmt.Fprintln(c, `{"ok":true,"state":"available","port":`+p+`}`)
					} else {
						_, e = fmt.Fprintln(c, `{"ok":true,"ports":[`+p+`]}`)
					}
				}
				done <- e
			}()
			cmd := exec.Command(os.Args[0], "-test.run=^TestViewCLI$")
			cmd.Env = append(os.Environ(), "USB_TEST_VIEW_SOCKET="+path, "USB_TEST_VIEW_OP="+op)
			b, err := cmd.CombinedOutput()
			if deny {
				if cmd.ProcessState == nil || cmd.ProcessState.ExitCode() != 3 || string(b) != "invalid or unsupported controller observation\n" {
					t.Fatalf("unexpected refusal %v %q", err, b)
				}
				if e := <-done; e != nil {
					t.Fatal(e)
				}
				return
			}
			if err != nil {
				t.Fatalf("%v %s", err, b)
			}
			if err := <-done; err != nil {
				t.Fatal(err)
			}
			want := `{"schema":"usb-fabric/port-view/v1","id":"p","device":"keyboard","generation":"7","state":"held","held":true,"freshness":"unknown","guest_proof":"unknown"}`
			if string(b) != want+"\n" {
				t.Fatalf("unexpected view %q", b)
			}
		})
	}
}
