package main

import (
	"encoding/json"
	"errors"
	"strconv"
)

// This projection describes an observation, never permission to act.
// The current actuator has no timestamp or independent guest evidence.
type portView struct {
	Schema     string `json:"schema"`
	ID         string `json:"id"`
	Device     string `json:"device"`
	Generation string `json:"generation"`
	State      string `json:"state"`
	Held       bool   `json:"held"`
	Freshness  string `json:"freshness"`
	GuestProof string `json:"guest_proof"`
}

type observedPort struct {
	Protocol, ID, Device, State string
	Generation                  *uint64
	Held, Occupied              *bool
}

func projectPort(op string, raw []byte, expired bool) (portView, error) {
	var msg struct {
		OK           bool
		Error, State string
		Port         *observedPort
		Ports        []observedPort
	}
	v := portView{Schema: "usb-fabric/port-view/v1", State: "unknown", Freshness: "unknown", GuestProof: "unknown"}
	bad := errors.New("invalid or unsupported controller observation")
	if err := json.Unmarshal(raw, &msg); err != nil {
		return v, err
	}
	if !msg.OK || msg.Error != "" {
		return v, bad
	}
	var p *observedPort
	switch {
	case op == "status" && msg.Port != nil && msg.Ports == nil && msg.State == msg.Port.State:
		p = msg.Port
	case op == "ports" && msg.Port == nil && len(msg.Ports) == 1:
		p = &msg.Ports[0]
	default:
		return v, bad
	}
	if p.Protocol != "usb-fabric-r27/v1" || p.ID == "" || p.Device == "" || p.Generation == nil || p.Held == nil || p.Occupied == nil {
		return v, bad
	}
	v.ID, v.Device, v.Generation, v.Held = p.ID, p.Device, strconv.FormatUint(*p.Generation, 10), *p.Held
	switch {
	case v.Held:
		v.State = "held"
	case *p.Occupied != (p.State != "available"):
		v.State = "unknown"
	case p.State == "available" || p.State == "attached" || p.State == "reserved" || p.State == "quarantined":
		v.State = p.State
	}
	if expired {
		v.Freshness = "stale"
		if !v.Held {
			v.State = "unknown"
		}
	}
	return v, nil
}
