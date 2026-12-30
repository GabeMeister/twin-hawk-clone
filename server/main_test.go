package main

import (
	"encoding/json"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func setup(t *testing.T) (*server, string) {
	db, secret, err := openDB(filepath.Join(t.TempDir(), "t.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { db.Close() })
	s := &server{db: db, secret: secret}
	ts := httptest.NewServer(s.routes(nil))
	t.Cleanup(ts.Close)
	return s, ts.URL
}

func post(t *testing.T, c *http.Client, url string, body any) (int, map[string]any) {
	b, _ := json.Marshal(body)
	res, err := c.Post(url, "application/json", strings.NewReader(string(b)))
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	out := map[string]any{}
	json.NewDecoder(res.Body).Decode(&out)
	return res.StatusCode, out
}

func player() *http.Client {
	jar, _ := cookiejar.New(nil)
	return &http.Client{Jar: jar}
}

func TestScores(t *testing.T) {
	s, url := setup(t)
	run := func() string { return s.newRun(time.Now().Add(-5 * time.Minute)) }
	for i, name := range []string{"Ann", "Bob", "Cy", "Dee"} {
		if code, out := post(t, player(), url+"/api/score", map[string]any{"token": run(), "ms": 10000 * (i + 1), "name": name}); code != 200 {
			t.Fatal(name, code, out)
		}
	}
	gabe := player()
	post(t, gabe, url+"/api/score", map[string]any{"token": run(), "ms": 35000, "name": "Gabe"})
	// The cookie remembers the name, and a worse score doesn't replace the best.
	code, out := post(t, gabe, url+"/api/score", map[string]any{"token": run(), "ms": 5000})
	if code != 200 || out["name"] != "Gabe" || out["best"] != 35000.0 || out["rank"] != 2.0 || out["newBest"] != false {
		t.Fatal(code, out)
	}
	top := out["top"].([]any)
	if len(top) != 3 || top[0].(map[string]any)["name"] != "Dee" || top[1].(map[string]any)["name"] != "Gabe" {
		t.Fatal(top)
	}
	var players, plays int
	s.db.QueryRow(`SELECT count(*), sum(plays) FROM players`).Scan(&players, &plays)
	if players != 5 || plays != 6 {
		t.Fatal(players, plays)
	}
}

func TestRejectsBadScores(t *testing.T) {
	s, url := setup(t)
	old := s.newRun(time.Now().Add(-time.Minute))
	fresh := s.newRun(time.Now())
	c := player()
	for label, in := range map[string]map[string]any{
		"longer than the game": {"token": fresh, "ms": 60000, "name": "x"},
		"forged token":         {"token": "A" + old[1:] + "x", "ms": 1000, "name": "x"},
		"negative":             {"token": old, "ms": -1, "name": "x"},
		"no name":              {"token": old, "ms": 1000},
		"markup in name":       {"token": old, "ms": 1000, "name": "<b>x"},
		"long name":            {"token": old, "ms": 1000, "name": "abcdefghijklm"},
	} {
		if code, _ := post(t, c, url+"/api/score", in); code != 400 {
			t.Error(label, code)
		}
	}
	good := map[string]any{"token": old, "ms": 1000, "name": "x"}
	if code, _ := post(t, c, url+"/api/score", good); code != 200 {
		t.Error("good score refused", code)
	}
	if code, _ := post(t, c, url+"/api/score", good); code != 400 {
		t.Error("same game saved twice", code)
	}
}
