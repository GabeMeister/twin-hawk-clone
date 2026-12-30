// Serves the game and keeps the high scores in SQLite.
package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"database/sql"
	"embed"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io/fs"
	"log"
	"mime"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/signal"
	"path"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode"
	"unicode/utf8"

	_ "modernc.org/sqlite"
)

//go:embed web
var web embed.FS

const (
	maxName     = 12
	runLifetime = 6 * time.Hour
	// Nobody survives this long, so a longer score is fake.
	maxScoreMS = 20 * 60 * 1000
	// The game starts before the server hears about it, so allow for a slow network.
	startSlack   = 5 * time.Second
	cookieMaxAge = 400 * 24 * 3600
)

const schema = `
CREATE TABLE IF NOT EXISTS players (
	id INTEGER PRIMARY KEY,
	key_hash TEXT NOT NULL UNIQUE,
	name TEXT NOT NULL,
	best_ms INTEGER NOT NULL,
	best_at INTEGER NOT NULL,
	plays INTEGER NOT NULL,
	first_played INTEGER NOT NULL,
	last_played INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS players_best ON players (best_ms DESC, best_at);
CREATE TABLE IF NOT EXISTS used_runs (nonce TEXT PRIMARY KEY, used_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value BLOB NOT NULL);`

type server struct {
	db     *sql.DB
	secret []byte
	secure bool
	limit  limiter
}

type score struct {
	Name string `json:"name"`
	MS   int64  `json:"ms"`
}

// apiError is an error whose text is safe to show the player.
type apiError struct {
	status int
	msg    string
}

func (e apiError) Error() string { return e.msg }

func bad(msg string) error { return apiError{http.StatusBadRequest, msg} }

func openDB(file string) (*sql.DB, []byte, error) {
	db, err := sql.Open("sqlite", "file:"+file+"?_pragma=busy_timeout(5000)&_pragma=journal_mode(WAL)&_pragma=synchronous(FULL)")
	if err != nil {
		return nil, nil, err
	}
	db.SetMaxOpenConns(1)
	if _, err := db.Exec(schema); err != nil {
		return nil, nil, err
	}
	// The signing key lives in the database, so runs in progress survive a restart.
	if _, err := db.Exec(`INSERT OR IGNORE INTO settings VALUES ('run_secret', ?)`, randomBytes(32)); err != nil {
		return nil, nil, err
	}
	var secret []byte
	err = db.QueryRow(`SELECT value FROM settings WHERE key = 'run_secret'`).Scan(&secret)
	return db, secret, err
}

func randomBytes(n int) []byte {
	b := make([]byte, n)
	rand.Read(b)
	return b
}

// ---------- Runs ----------

func (s *server) sign(b []byte) []byte {
	m := hmac.New(sha256.New, s.secret)
	m.Write(b)
	return m.Sum(nil)
}

// newRun returns a signed note of when a game started.
func (s *server) newRun(now time.Time) string {
	b := binary.BigEndian.AppendUint64(randomBytes(16), uint64(now.UnixMilli()))
	return base64.RawURLEncoding.EncodeToString(append(b, s.sign(b)...))
}

// checkRun makes sure a score isn't longer than the time since its game started.
func (s *server) checkRun(token string, ms int64, now time.Time) (nonce string, err error) {
	b, err := base64.RawURLEncoding.DecodeString(token)
	if err != nil || len(b) != 24+sha256.Size || !hmac.Equal(b[24:], s.sign(b[:24])) {
		return "", bad("That game isn't valid")
	}
	age := now.Sub(time.UnixMilli(int64(binary.BigEndian.Uint64(b[16:24]))))
	if age > runLifetime {
		return "", bad("That game is too old to save")
	}
	if ms <= 0 || ms > maxScoreMS || time.Duration(ms)*time.Millisecond > age+startSlack {
		return "", bad("That score isn't valid")
	}
	return hex.EncodeToString(b[:16]), nil
}

// ---------- Players ----------

func cleanName(raw string) (string, error) {
	name := strings.Join(strings.Fields(raw), " ")
	if name == "" {
		return "", bad("Enter a name")
	}
	if !utf8.ValidString(name) || utf8.RuneCountInString(name) > maxName {
		return "", bad("Names can be up to 12 characters")
	}
	for _, r := range name {
		if !unicode.IsLetter(r) && !unicode.IsDigit(r) && !strings.ContainsRune(" _-.!", r) {
			return "", bad("Use letters, numbers, spaces and _ - . !")
		}
	}
	return name, nil
}

func hashKey(key string) string {
	h := sha256.Sum256([]byte(key))
	return hex.EncodeToString(h[:])
}

func cookie(r *http.Request, name string) string {
	c, err := r.Cookie(name)
	if err != nil {
		return ""
	}
	v, _ := url.QueryUnescape(c.Value)
	return v
}

func (s *server) setCookie(w http.ResponseWriter, name, value string) {
	http.SetCookie(w, &http.Cookie{
		Name: name, Value: url.QueryEscape(value), Path: "/", MaxAge: cookieMaxAge,
		HttpOnly: true, Secure: s.secure, SameSite: http.SameSiteLaxMode,
	})
}

// savedName is the name from the player's cookie, or "" if they need to enter one.
func savedName(r *http.Request) string {
	name, err := cleanName(cookie(r, "username"))
	if err != nil {
		return ""
	}
	return name
}

type querier interface {
	QueryContext(context.Context, string, ...any) (*sql.Rows, error)
}

func topScores(ctx context.Context, q querier) ([]score, error) {
	rows, err := q.QueryContext(ctx, `SELECT name, best_ms FROM players ORDER BY best_ms DESC, best_at LIMIT 3`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	top := []score{}
	for rows.Next() {
		var x score
		if err := rows.Scan(&x.Name, &x.MS); err != nil {
			return nil, err
		}
		top = append(top, x)
	}
	return top, rows.Err()
}

// ---------- API ----------

func (s *server) getTop(w http.ResponseWriter, r *http.Request) (any, error) {
	top, err := topScores(r.Context(), s.db)
	return map[string]any{"top": top, "name": savedName(r)}, err
}

func (s *server) postRun(w http.ResponseWriter, r *http.Request) (any, error) {
	return map[string]string{"token": s.newRun(time.Now())}, nil
}

func (s *server) postScore(w http.ResponseWriter, r *http.Request) (any, error) {
	var in struct {
		Token, Name string
		MS          int64
	}
	if err := readJSON(w, r, &in); err != nil {
		return nil, err
	}
	if in.Name == "" {
		in.Name = savedName(r)
	}
	name, err := cleanName(in.Name)
	if err != nil {
		return nil, err
	}
	now := time.Now()
	nonce, err := s.checkRun(in.Token, in.MS, now)
	if err != nil {
		return nil, err
	}
	key := cookie(r, "player")
	if len(key) != 32 {
		key = hex.EncodeToString(randomBytes(16))
	}
	hash := hashKey(key)

	tx, err := s.db.BeginTx(r.Context(), nil)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	if _, err := tx.Exec(`DELETE FROM used_runs WHERE used_at < ?`, now.Add(-2*runLifetime).UnixMilli()); err != nil {
		return nil, err
	}
	res, err := tx.Exec(`INSERT OR IGNORE INTO used_runs VALUES (?, ?)`, nonce, now.UnixMilli())
	if err != nil {
		return nil, err
	}
	if n, _ := res.RowsAffected(); n == 0 {
		return nil, bad("That score is already saved")
	}
	var before int64
	if err := tx.QueryRow(`SELECT best_ms FROM players WHERE key_hash = ?`, hash).Scan(&before); err != nil && !errors.Is(err, sql.ErrNoRows) {
		return nil, err
	}
	if _, err := tx.Exec(`
		INSERT INTO players (key_hash, name, best_ms, best_at, plays, first_played, last_played)
		VALUES (?1, ?2, ?3, ?4, 1, ?4, ?4)
		ON CONFLICT (key_hash) DO UPDATE SET
			name = ?2,
			best_at = CASE WHEN ?3 > best_ms THEN ?4 ELSE best_at END,
			best_ms = max(best_ms, ?3),
			plays = plays + 1,
			last_played = ?4`, hash, name, in.MS, now.UnixMilli()); err != nil {
		return nil, err
	}
	best := max(before, in.MS)
	var rank int
	if err := tx.QueryRow(`
		SELECT count(*) FROM players a, players b WHERE b.key_hash = ?
		AND (a.best_ms > b.best_ms OR (a.best_ms = b.best_ms AND a.best_at <= b.best_at))`, hash).Scan(&rank); err != nil {
		return nil, err
	}
	top, err := topScores(r.Context(), tx)
	if err != nil {
		return nil, err
	}
	if err := tx.Commit(); err != nil {
		return nil, err
	}
	s.setCookie(w, "player", key)
	s.setCookie(w, "username", name)
	return map[string]any{"name": name, "best": best, "newBest": in.MS > before, "rank": rank, "top": top}, nil
}

func (s *server) postName(w http.ResponseWriter, r *http.Request) (any, error) {
	var in struct{ Name string }
	if err := readJSON(w, r, &in); err != nil {
		return nil, err
	}
	name, err := cleanName(in.Name)
	if err != nil {
		return nil, err
	}
	if _, err := s.db.ExecContext(r.Context(), `UPDATE players SET name = ? WHERE key_hash = ?`, name, hashKey(cookie(r, "player"))); err != nil {
		return nil, err
	}
	top, err := topScores(r.Context(), s.db)
	if err != nil {
		return nil, err
	}
	s.setCookie(w, "username", name)
	return map[string]any{"name": name, "top": top}, nil
}

func readJSON(w http.ResponseWriter, r *http.Request, v any) error {
	if json.NewDecoder(http.MaxBytesReader(w, r.Body, 2048)).Decode(v) != nil {
		return bad("Bad request")
	}
	return nil
}

func (s *server) api(h func(http.ResponseWriter, *http.Request) (any, error)) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		var body any
		var err error
		switch {
		case !s.limit.allow(s.clientIP(r), time.Now()):
			err = apiError{http.StatusTooManyRequests, "Too many requests. Try again in a minute"}
		// Other sites can't send JSON here without permission, which we never give.
		case r.Method == http.MethodPost && !strings.HasPrefix(r.Header.Get("Content-Type"), "application/json"):
			err = bad("Bad request")
		default:
			body, err = h(w, r)
		}
		if err != nil {
			var e apiError
			if !errors.As(err, &e) {
				log.Printf("%s: %v", r.URL.Path, err)
				e = apiError{http.StatusInternalServerError, "Something went wrong"}
			}
			w.WriteHeader(e.status)
			body = map[string]string{"error": e.msg}
		}
		json.NewEncoder(w).Encode(body)
	}
}

// ---------- Rate limit ----------

// limiter allows each address 60 API calls a minute.
type limiter struct {
	mu     sync.Mutex
	window int64
	seen   map[string]int
}

func (l *limiter) allow(ip string, now time.Time) bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	if m := now.Unix() / 60; m != l.window || l.seen == nil {
		l.window, l.seen = m, map[string]int{}
	}
	l.seen[ip]++
	return l.seen[ip] <= 60
}

func (s *server) clientIP(r *http.Request) string {
	// Only Fly's proxy can be trusted to set this header.
	if ip := r.Header.Get("Fly-Client-IP"); s.secure && ip != "" {
		return ip
	}
	host, _, _ := net.SplitHostPort(r.RemoteAddr)
	return host
}

// ---------- Files ----------

type asset struct {
	raw, zipped []byte
	mime, etag  string
}

func loadAssets() (map[string]asset, error) {
	files := map[string]asset{}
	err := fs.WalkDir(web, "web", func(p string, d fs.DirEntry, err error) error {
		if err != nil || d.IsDir() {
			return err
		}
		raw, err := web.ReadFile(p)
		if err != nil {
			return err
		}
		sum := sha256.Sum256(raw)
		a := asset{raw: raw, etag: `"` + hex.EncodeToString(sum[:8]) + `"`}
		switch path.Ext(p) {
		case ".wasm":
			a.mime = "application/wasm"
		case ".woff2":
			a.mime = "font/woff2"
		case ".webp":
			a.mime = "image/webp"
		case ".js":
			a.mime = "text/javascript; charset=utf-8"
		default:
			a.mime = mime.TypeByExtension(path.Ext(p))
		}
		if ext := path.Ext(p); ext != ".woff2" && ext != ".webp" {
			var buf bytes.Buffer
			z, _ := gzip.NewWriterLevel(&buf, gzip.BestCompression)
			z.Write(raw)
			z.Close()
			a.zipped = buf.Bytes()
		}
		files[strings.TrimPrefix(p, "web")] = a
		return nil
	})
	files["/"] = files["/index.html"]
	return files, err
}

func serveAssets(files map[string]asset) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		a, ok := files[r.URL.Path]
		if !ok {
			http.NotFound(w, r)
			return
		}
		h := w.Header()
		h.Set("Content-Type", a.mime)
		h.Set("ETag", a.etag)
		h.Set("Vary", "Accept-Encoding")
		h.Set("Cache-Control", "no-cache")
		if r.Header.Get("If-None-Match") == a.etag {
			w.WriteHeader(http.StatusNotModified)
			return
		}
		body := a.raw
		if a.zipped != nil && strings.Contains(r.Header.Get("Accept-Encoding"), "gzip") {
			h.Set("Content-Encoding", "gzip")
			body = a.zipped
		}
		w.Write(body)
	}
}

func (s *server) routes(files map[string]asset) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/top", s.api(s.getTop))
	mux.HandleFunc("POST /api/run", s.api(s.postRun))
	mux.HandleFunc("POST /api/score", s.api(s.postScore))
	mux.HandleFunc("POST /api/name", s.api(s.postName))
	mux.HandleFunc("GET /", serveAssets(files))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		h := w.Header()
		h.Set("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
		h.Set("X-Content-Type-Options", "nosniff")
		h.Set("Referrer-Policy", "no-referrer")
		if s.secure {
			h.Set("Strict-Transport-Security", "max-age=31536000")
		}
		mux.ServeHTTP(w, r)
	})
}

// dropRoot hands the data folder to an ordinary user and becomes that user.
// Fly mounts volumes as root, so the server has to start as root.
func dropRoot(dir string) error {
	const id = 65532
	if os.Getuid() != 0 {
		return nil
	}
	err := filepath.WalkDir(dir, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			if p != dir && errors.Is(err, fs.ErrPermission) {
				return nil
			}
			return err
		}
		if d.Name() == "lost+found" {
			return fs.SkipDir
		}
		return os.Lchown(p, id, id)
	})
	if err != nil {
		return err
	}
	if err := syscall.Setgroups(nil); err != nil {
		return err
	}
	if err := syscall.Setgid(id); err != nil {
		return err
	}
	return syscall.Setuid(id)
}

func main() {
	file := os.Getenv("DB_PATH")
	if file == "" {
		file = "scores.db"
	}
	if os.Getenv("FLY_APP_NAME") != "" {
		if err := dropRoot(filepath.Dir(file)); err != nil {
			log.Fatal(err)
		}
	}
	db, secret, err := openDB(file)
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	files, err := loadAssets()
	if err != nil {
		log.Fatal(err)
	}
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	s := &server{db: db, secret: secret, secure: os.Getenv("FLY_APP_NAME") != ""}
	srv := &http.Server{Addr: ":" + port, Handler: s.routes(files), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 30 * time.Second, IdleTimeout: 2 * time.Minute}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	go func() {
		<-ctx.Done()
		c, cancel := context.WithTimeout(context.Background(), 4*time.Second)
		defer cancel()
		srv.Shutdown(c)
	}()
	log.Printf("listening on %s", srv.Addr)
	if err := srv.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}
