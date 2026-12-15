/* winview -- a standalone SDL2 viewer for the SIMPOS window system's
   screen, keyboard and mouse (OURS, 2026-11-26).

   Owner, 2026-11-26: "Figure out how to do emulate the mouse, keyboard and
   screen in bluesim." and "It's okay to make an emulator to go with this
   so we can test look and feel".  The viewer is the emulated monitor,
   keyboard and mouse.  It is a separate program, so that both the Bluesim
   window hardware (bsv/WinHostDev.c, a client) and the fast software
   window stack (kl0 and psi/windev.py, a later client) can drive it.  The
   protocol is docs/simpos/winview_protocol.md; tools/winview_client.py is
   a stdlib Python client of it.

   It listens on a Unix socket and serves one client at a time:
     in   H (size, title), F (a whole 1-bit frame), R (a rectangle), T (title)
     out  K (a key, by USB HID usage = SDL_Scancode), M (the mouse moved),
          B (a button), Q (the window was closed), W (the time of the
          next K, M or B: SDL's event timestamp, ms), E (a --play file's
          end), C (with --text: typed text, UTF-8).  W and E were added
          2026-11-26 for the live view's real-time PS/2 model
          (bsv/WinHostDev.c), C 2026-12-14; a client that does not know
          them skips them by their length (the protocol's rule).
     the clipboard bridge (2026-12-14, OURS): in P (UTF-8 text: set the
          host's clipboard), out V (UTF-8 text: the host's clipboard
          changed, sent on SDL_CLIPBOARDUPDATE, focus gained or Cmd-V,
          never the text it last sent or set; an --events `MS V HEX` line
          sets SDL's clipboard and sends V).  V, not C: C is --text's
          typed text (2026-12-15).
   A dot of 1 is black on white paper (the PSI's, TM-115 p74-76).
   Mouse positions are clamped to the screen: SDL reports positions
   outside the window while a button is held (a drag past the edge).

   Use:  winview SOCKET [--scale N] [--dump FILE.pbm] [--fake-events]
                        [--frames N] [--play FILE] [--events FILE]
                        [--linger MS] [--no-fit] [--text]
     --scale N      each dot N x N pixels (default 1; 2 for 640 x 480); a
                    window larger than the display's usable area is made
                    smaller to fit (unless --no-fit or the dummy driver),
                    and it can be resized: the mouse is always reported in
                    dots, by the window's real size (window M11, 2026-11-26)
     --dump FILE    write each frame received as a P4 PBM (for checks).
                    Every PBM written goes through FILE.tmp and a rename,
                    so a reader never sees half a frame (M11)
     --fake-events  after the first frame, push a key A press and release,
                    a mouse motion to (10, 20) and a left click there into
                    SDL's own queue, so they go out through the same code
                    as a user's (the headless self-check: SDL_VIDEODRIVER=dummy)
     --frames N     exit after N frames received
     --play FILE    after the first frame, push FILE's input into SDL's own
                    queue at its wall-clock times (a scripted user: the
                    same code path as a real one).  One action a line,
                    screen dots, B one of l m r, U a hex HID usage:
                      wait MS            the next action MS ms later
                      move X Y           one motion event
                      glide X Y MS [STEP]  motion every STEP ms (default 8:
                                         a 125 Hz mouse; 1: a 1,000 Hz one)
                                         from the last position to (X, Y)
                      drift X Y MS [STEP]  the same, alongside the next actions
                      down B X Y, up B X Y
                      click B X Y [HOLD] down, HOLD ms (80), up
                      key U [HOLD]       a key down, HOLD ms (60), up
                      type TEXT          letters, digits and spaces, 60 ms
                                         down, 60 ms apart (Shift around
                                         capitals)
                      end                send E (the client may finish)
     --events FILE  (window M11, OURS) after the first frame, push the
                    file's events into SDL's queue at their times (the
                    first one at once): tools/simpos_live.py's event lines
                    `MS K DOWN USAGE`, `MS M X Y`, `MS B BUTTON DOWN X Y`
                    (X, Y in dots; other lines ignored), so a recorded
                    session goes out through the same code as a user's
     --linger MS    with --events: once all are pushed and no frame has
                    come for MS ms (default 3000), close (Q) and exit
     --text         (2026-12-14, OURS; tools/simpos_live.py passes it) the
                    host's keyboard layout and input method: a key that
                    types a character goes out as the character SDL's text
                    input gives (C, UTF-8: the layout's, e.g. `@` from a
                    JIS keyboard's key right of P, or a Japanese input
                    method's committed kana and kanji), not as its K; the
                    rest stay K (Ctrl or Alt held, Return, Backspace, Tab,
                    Esc, the arrows, F-keys, Insert, Delete, Pause, keypad
                    Enter, the modifiers).  Alt (Option) + a character key
                    is C of the layout's unshifted character for that key
                    (SDL_GetKeyFromScancode; the client adds Meta's ESC).
                    A key whose down was not sent as K sends no up.  While
                    an input method composes (SDL_TEXTEDITING), keys go to
                    it only.  Events pushed by --events, --play and
                    --fake-events (window id 0) always go out as K.
                    --events takes `MS C HEX` lines too (one character,
                    by its Unicode code point): pushed as SDL_TEXTINPUT
   Keys with Cmd (SDL's GUI modifier) are the viewer's own, not sent:
   Cmd-S writes the frame shown as winview_N.pbm next to the socket.  On
   exit the frame shown is written as winview_last.pbm there.
   Build: tools/winview/build.sh (cc, pkg-config sdl2).
*/
#include <SDL.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

static int lfd = -1, cfd = -1;
static SDL_Window *win;
static SDL_Renderer *ren;
static SDL_Texture *tex;
static int W = 640, H = 480, scale = 1;
static uint32_t *pix;                 /* W x H ARGB */
static const char *dump;
static long nframes, maxframes;
static int fake, faked;
static const char *events_path;
static long linger = 3000;
static int nofit;
static uint32_t last_frame;            /* SDL ms of the last frame received */
static char sockdir[1024] = ".";
static int nsaved;
/* the clipboard bridge (2026-12-14, OURS): the text this viewer last put
   on the host clipboard (a P message) and last sent (a V message) */
static char *clip_set, *clip_sent;
static int textmode;                   /* --text */
static int composing;                  /* an input method's text is being composed */
static uint8_t ksent[SDL_NUM_SCANCODES]; /* --text: the key's down went out as K */

static int write_all(int fd, const void *p, size_t n)
{
    const uint8_t *b = p;
    while (n) {
        ssize_t k = write(fd, b, n);
        if (k < 0 && (errno == EINTR || errno == EAGAIN)) continue;
        if (k <= 0) return -1;
        b += k; n -= (size_t)k;
    }
    return 0;
}

static void send_msg(char typ, const uint8_t *p, uint32_t len)
{
    if (cfd < 0) return;
    uint8_t h[5] = {(uint8_t)typ, len >> 24, len >> 16, len >> 8, len};
    if (write_all(cfd, h, 5) || write_all(cfd, p, len)) { close(cfd); cfd = -1; }
}

static void resize(int w, int h)
{
    W = w; H = h;
    free(pix);
    pix = malloc((size_t)W * H * 4);
    for (int i = 0; i < W * H; i++) pix[i] = 0xffffffff;
    if (tex) SDL_DestroyTexture(tex);
    int ww = W * scale, wh = H * scale;
    SDL_Rect r;
    const char *drv = SDL_GetCurrentVideoDriver();
    if (!nofit && !(drv && !strcmp(drv, "dummy")) && !SDL_GetDisplayUsableBounds(0, &r)
        && r.w > 0 && r.h > 60 && (ww > r.w || wh > r.h - 30)) {
        /* fit the usable area (less a title bar), keeping the aspect */
        double k = (double)r.w / ww, k2 = (double)(r.h - 30) / wh;
        if (k2 < k) k = k2;
        ww = (int)(ww * k); wh = (int)(wh * k);
        fprintf(stderr, "winview: the window is made %d x %d to fit the display\n", ww, wh);
    }
    SDL_SetWindowSize(win, ww, wh);
    tex = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, W, H);
}

/* where the frame is drawn in the window: the largest W x H rectangle of
   the frame's own aspect, centred (2026-12-14, owner: "still looks
   compressed": macOS clamps a 1,280 x 1,024 window to a shorter screen,
   and the frame was stretched to it; now it keeps its shape, with bars
   beside it, and dot_of / win_of map through the same rectangle) */
static void view_rect(SDL_Rect *v)
{
    int ww, wh;
    SDL_GetWindowSize(win, &ww, &wh);
    if (ww <= 0 || wh <= 0) { v->x = v->y = 0; v->w = W * scale; v->h = H * scale; return; }
    if ((long)ww * H <= (long)wh * W) { v->w = ww; v->h = (int)((long)ww * H / W); }
    else { v->h = wh; v->w = (int)((long)wh * W / H); }
    v->x = (ww - v->w) / 2; v->y = (wh - v->h) / 2;
}

static void present(void)
{
    SDL_Rect v;
    view_rect(&v);
    SDL_UpdateTexture(tex, NULL, pix, W * 4);
    SDL_SetRenderDrawColor(ren, 64, 64, 64, 255);
    SDL_RenderClear(ren);
    SDL_RenderCopy(ren, tex, NULL, &v);
    SDL_RenderPresent(ren);
}

static void write_pbm(const char *path)
{
    char tmp[1300];
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    FILE *f = fopen(tmp, "wb");
    if (!f) { perror(tmp); return; }
    fprintf(f, "P4\n%d %d\n", W, H);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x += 8) {
            int v = 0;
            for (int k = 0; k < 8; k++)
                v = v << 1 | (x + k < W && pix[y * W + x + k] == 0xff000000u);
            fputc(v, f);
        }
    fclose(f);
    if (rename(tmp, path)) perror(path);
}

static void write_dump(void)
{
    if (dump) write_pbm(dump);
}

/* the frame shown, next to the socket: winview_N.pbm (Cmd-S) or
   winview_last.pbm (on exit) */
static void save_shown(const char *name)
{
    char p[1200];
    snprintf(p, sizeof p, "%s/%s", sockdir, name);
    write_pbm(p);
    fprintf(stderr, "winview: the frame shown written to %s\n", p);
}

/* a rectangle of 1-bit rows (MSB first, rows padded to a byte) at (x, y) */
static void blit(int x0, int y0, int w, int h, const uint8_t *rows)
{
    int rb = (w + 7) / 8;
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int X = x0 + x, Y = y0 + y;
            if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
            int on = rows[y * rb + x / 8] >> (7 - (x & 7)) & 1;
            pix[Y * W + X] = on ? 0xff000000u : 0xffffffffu;
        }
}

static uint8_t *ibuf;
static size_t ibn, icap;

static void handle(char typ, const uint8_t *p, uint32_t len)
{
    switch (typ) {
    case 'H':
        if (len >= 4) {
            resize(p[0] << 8 | p[1], p[2] << 8 | p[3]);
            char t[128];
            int n = len - 4 < sizeof t - 1 ? (int)len - 4 : (int)sizeof t - 1;
            memcpy(t, p + 4, n); t[n] = 0;
            SDL_SetWindowTitle(win, n ? t : "winview");
        }
        break;
    case 'T': {
        char t[128];
        int n = len < sizeof t - 1 ? (int)len : (int)sizeof t - 1;
        memcpy(t, p, n); t[n] = 0;
        SDL_SetWindowTitle(win, t);
        break; }
    case 'F':
        if (len >= 4) {
            int w = p[0] << 8 | p[1], h = p[2] << 8 | p[3];
            if (w != W || h != H) resize(w, h);
            if (len >= 4 + (uint32_t)((w + 7) / 8) * h) blit(0, 0, w, h, p + 4);
            nframes++;
            last_frame = SDL_GetTicks();
            write_dump();
            present();
        }
        break;
    case 'R':
        if (len >= 8) {
            int x = p[0] << 8 | p[1], y = p[2] << 8 | p[3], w = p[4] << 8 | p[5], h = p[6] << 8 | p[7];
            if (len >= 8 + (uint32_t)((w + 7) / 8) * h) blit(x, y, w, h, p + 8);
            nframes++;
            last_frame = SDL_GetTicks();
            write_dump();
            present();
        }
        break;
    case 'P': {
        /* the clipboard bridge: the whiteboard's text to the host clipboard */
        char *t = malloc(len + 1);
        memcpy(t, p, len); t[len] = 0;
        SDL_SetClipboardText(t);
        free(clip_set);
        clip_set = t;
        break; }
    }
}

/* the clipboard bridge: the host clipboard's text to the client as V,
   unless (FORCE aside) it is the text sent last or the text this viewer
   put there itself (a P coming back) */
static void clip_offer(int force)
{
    if (cfd < 0 || !SDL_HasClipboardText()) return;
    char *t = SDL_GetClipboardText();
    if (!t) return;
    if (force || ((!clip_set || strcmp(t, clip_set)) && (!clip_sent || strcmp(t, clip_sent)))) {
        send_msg('V', (const uint8_t *)t, (uint32_t)strlen(t));
        free(clip_sent);
        clip_sent = strdup(t);
    }
    SDL_free(t);
}

static void read_client(void)
{
    for (;;) {
        if (icap - ibn < 65536) { icap = icap * 2 + 65536; ibuf = realloc(ibuf, icap); }
        ssize_t k = read(cfd, ibuf + ibn, icap - ibn);
        if (k == 0) { close(cfd); cfd = -1; ibn = 0; fprintf(stderr, "winview: the client left\n"); return; }
        if (k < 0) return;
        ibn += (size_t)k;
        size_t o = 0;
        while (ibn - o >= 5) {
            uint32_t len = (uint32_t)ibuf[o + 1] << 24 | ibuf[o + 2] << 16 | ibuf[o + 3] << 8 | ibuf[o + 4];
            if (ibn - o < 5 + (size_t)len) break;
            handle((char)ibuf[o], ibuf + o + 5, len);
            o += 5 + len;
        }
        memmove(ibuf, ibuf + o, ibn - o);
        ibn -= o;
    }
}

static void put16(uint8_t *p, int v) { p[0] = (uint8_t)(v >> 8); p[1] = (uint8_t)v; }
static void send_time(uint32_t t);

/* window M11: a window position in dots, by the window's real size (it
   may have been fitted to the display or resized), clamped to the screen
   (SDL reports positions outside the window while a button is held) */
static int dot_of(int v, int dots, int horizontal)
{
    SDL_Rect r;
    view_rect(&r);
    int n = horizontal ? r.w : r.h;
    v -= horizontal ? r.x : r.y;
    long d = n > 0 ? (long)v * dots / n : v / scale;
    return d < 0 ? 0 : d >= dots ? dots - 1 : (int)d;
}

/* a dot's window position (the inverse of dot_of, rounded up so that it
   maps back to the same dot) */
static int win_of(int d, int dots, int horizontal)
{
    SDL_Rect r;
    view_rect(&r);
    long n = horizontal ? r.w : r.h;
    return (horizontal ? r.x : r.y) + (n > 0 ? (int)(((long)d * n + dots - 1) / dots) : d * scale);
}

/* code point C as UTF-8 in OUT (at least 5 bytes), 0-terminated */
static int utf8(unsigned c, char *out)
{
    int n = 0;
    if (c < 0x80) out[n++] = (char)c;
    else if (c < 0x800) { out[n++] = (char)(0xc0 | c >> 6); out[n++] = (char)(0x80 | (c & 63)); }
    else if (c < 0x10000) {
        out[n++] = (char)(0xe0 | c >> 12); out[n++] = (char)(0x80 | (c >> 6 & 63));
        out[n++] = (char)(0x80 | (c & 63));
    } else {
        out[n++] = (char)(0xf0 | c >> 18); out[n++] = (char)(0x80 | (c >> 12 & 63));
        out[n++] = (char)(0x80 | (c >> 6 & 63)); out[n++] = (char)(0x80 | (c & 63));
    }
    out[n] = 0;
    return n;
}

/* --text (2026-12-14, OURS): does key S type a character (which SDL's
   text input then gives)?  By the layout's key code: a printing one, not
   a named key's (Return 13, Tab 9, Backspace 8, Esc 27, Delete 127) and
   not one SDL names by its scancode (the arrows, F-keys, modifiers, the
   JIS 英数/かな LANG keys); the keypad's character keys too (their text
   comes with Num Lock; Num Lock off they type nothing, as before) */
static int text_key(SDL_Scancode s)
{
    SDL_Keycode k = SDL_GetKeyFromScancode(s);
    if ((s >= SDL_SCANCODE_KP_DIVIDE && s <= SDL_SCANCODE_KP_PLUS) ||
        (s >= SDL_SCANCODE_KP_1 && s <= SDL_SCANCODE_KP_PERIOD))
        return 1;
    return !(k & SDLK_SCANCODE_MASK) && k >= 0x20 && k != 0x7f;
}

/* a key event: K (and its W), or with --text the rules above */
static void key_event(const SDL_KeyboardEvent *k)
{
    uint8_t p[8];
    SDL_Scancode s = k->keysym.scancode;
    int down = k->type == SDL_KEYDOWN;
    if (textmode && k->windowID && (unsigned)s < SDL_NUM_SCANCODES) {
        if (!down) {
            if (!ksent[s]) return;              /* its down went as text, or nowhere */
            ksent[s] = 0;
        } else {
            Uint16 m = k->keysym.mod;
            if (composing) return;              /* the input method's key */
            if (!(m & KMOD_CTRL) && text_key(s)) {
                if (m & KMOD_ALT) {
                    /* Alt (Option) + a key: the layout's character, not
                       the Option character text input would give */
                    SDL_Keycode c = SDL_GetKeyFromScancode(s);
                    char t[8];
                    if ((m & KMOD_SHIFT) && c >= 'a' && c <= 'z') c -= 32;
                    if (c & SDLK_SCANCODE_MASK) return;
                    int n = utf8((unsigned)c, t);
                    send_time(k->timestamp);
                    send_msg('C', (const uint8_t *)t, (uint32_t)n);
                }
                return;                         /* SDL_TEXTINPUT brings it */
            }
            ksent[s] = 1;
        }
    }
    send_time(k->timestamp);
    p[0] = (uint8_t)down; put16(p + 1, s);
    send_msg('K', p, 3);
}

/* --text: committed text (the layout's character, an input method's
   kana or kanji), less control characters; none while Ctrl, Alt or GUI is
   held (Ctrl and Alt keys went as K or as the layout's character above) */
static void text_event(const SDL_TextInputEvent *e)
{
    if (!textmode) return;
    composing = 0;
    if (SDL_GetModState() & (KMOD_CTRL | KMOD_ALT | KMOD_GUI)) return;
    uint8_t t[sizeof e->text];
    uint32_t n = 0;
    for (const unsigned char *c = (const unsigned char *)e->text; *c && n < sizeof t; c++)
        if (*c >= 0x20 && *c != 0x7f) t[n++] = *c;
    if (!n) return;
    send_time(e->timestamp);
    send_msg('C', t, n);
}

/* --events (window M11): the file's events, pushed at their times */
struct ev { long ms; char typ; int a[4]; char *text; };
static struct ev *evs;
static int nevs, evi;
static uint32_t ev_t0;

static void load_events(void)
{
    FILE *f = fopen(events_path, "r");
    if (!f) { perror(events_path); exit(1); }
    char ln[8192];
    int cap = 0;
    while (fgets(ln, sizeof ln, f)) {
        struct ev e;
        char t[4];
        int ok = 0;
        memset(&e, 0, sizeof e);
        if (ln[0] == '#' || sscanf(ln, "%ld %3s", &e.ms, t) != 2) continue;
        e.typ = t[0];
        if (e.typ == 'K') ok = sscanf(ln, "%*d %*s %d %x", &e.a[0], &e.a[1]) == 2;
        else if (e.typ == 'M') ok = sscanf(ln, "%*d %*s %d %d", &e.a[0], &e.a[1]) == 2;
        else if (e.typ == 'B') ok = sscanf(ln, "%*d %*s %d %d %d %d", &e.a[0], &e.a[1], &e.a[2], &e.a[3]) == 4;
        else if (e.typ == 'V') {
            /* the clipboard bridge: MS V HEX, the host's text in UTF-8 hex */
            char hex[8192] = "";
            sscanf(ln, "%*d %*s %8191s", hex);
            size_t n = strlen(hex) / 2;
            e.text = malloc(n + 1);
            for (size_t i = 0; i < n; i++) { unsigned v; sscanf(hex + 2 * i, "%2x", &v); e.text[i] = (char)v; }
            e.text[n] = 0;
            ok = 1;
        }
        else if (e.typ == 'C') ok = sscanf(ln, "%*d %*s %x", &e.a[0]) == 1;
        if (!ok) continue;
        if (nevs == cap) { cap = cap * 2 + 64; evs = realloc(evs, cap * sizeof *evs); }
        evs[nevs++] = e;
    }
    fclose(f);
    fprintf(stderr, "winview: %d events from %s\n", nevs, events_path);
}

static void push_events(void)
{
    uint32_t now = SDL_GetTicks();
    if (!ev_t0) ev_t0 = now ? now : 1;
    while (evi < nevs && (long)(now - ev_t0) >= evs[evi].ms - evs[0].ms) {
        struct ev *v = &evs[evi++];
        SDL_Event e;
        memset(&e, 0, sizeof e);
        if (v->typ == 'V') {
            /* the host's clipboard changes (as a Cmd-C in another
               application would): set it, then offer it as the update would */
            SDL_SetClipboardText(v->text);
            clip_offer(1);
            continue;
        }
        if (v->typ == 'C') {
            e.type = SDL_TEXTINPUT;
            utf8(v->a[0], e.text.text);
        } else if (v->typ == 'K') {
            e.type = v->a[0] ? SDL_KEYDOWN : SDL_KEYUP;
            e.key.keysym.scancode = (SDL_Scancode)v->a[1];
            e.key.state = v->a[0] ? SDL_PRESSED : SDL_RELEASED;
        } else if (v->typ == 'M') {
            e.type = SDL_MOUSEMOTION;
            e.motion.x = win_of(v->a[0], W, 1); e.motion.y = win_of(v->a[1], H, 0);
        } else {
            e.type = v->a[1] ? SDL_MOUSEBUTTONDOWN : SDL_MOUSEBUTTONUP;
            e.button.button = v->a[0] == 0 ? SDL_BUTTON_LEFT : v->a[0] == 1 ? SDL_BUTTON_MIDDLE : SDL_BUTTON_RIGHT;
            e.button.state = v->a[1] ? SDL_PRESSED : SDL_RELEASED;
            e.button.x = win_of(v->a[2], W, 1); e.button.y = win_of(v->a[3], H, 0);
        }
        SDL_PushEvent(&e);
    }
}

static void push_fake(void)
{
    SDL_Event e;
    memset(&e, 0, sizeof e);
    e.type = SDL_KEYDOWN; e.key.keysym.scancode = SDL_SCANCODE_A; SDL_PushEvent(&e);
    e.type = SDL_KEYUP; SDL_PushEvent(&e);
    memset(&e, 0, sizeof e);
    e.type = SDL_MOUSEMOTION; e.motion.x = win_of(10, W, 1); e.motion.y = win_of(20, H, 0); SDL_PushEvent(&e);
    memset(&e, 0, sizeof e);
    e.type = SDL_MOUSEBUTTONDOWN; e.button.button = SDL_BUTTON_LEFT;
    e.button.x = win_of(10, W, 1); e.button.y = win_of(20, H, 0); SDL_PushEvent(&e);
    e.type = SDL_MOUSEBUTTONUP; SDL_PushEvent(&e);
}

/* ------------------------------------------------------------ --play */
typedef struct { uint32_t t; int kind, a, x, y, seq; } Act;   /* kind: SDL event type, 0 = E */
static Act *acts;
static int nacts, cacts, pacts;
static uint32_t play_t0;
static int play_started;

static void act(uint32_t t, int kind, int a, int x, int y)
{
    if (nacts == cacts) { cacts = cacts * 2 + 256; acts = realloc(acts, cacts * sizeof *acts); }
    acts[nacts] = (Act){t, kind, a, x, y, nacts};
    nacts++;
}

static int bnum(const char *s)
{
    return *s == 'l' ? SDL_BUTTON_LEFT : *s == 'm' ? SDL_BUTTON_MIDDLE : SDL_BUTTON_RIGHT;
}

static int char_usage(int c, int *shift)
{
    *shift = c >= 'A' && c <= 'Z';
    if (c >= 'a' && c <= 'z') return 4 + c - 'a';
    if (c >= 'A' && c <= 'Z') return 4 + c - 'A';
    if (c >= '1' && c <= '9') return 0x1e + c - '1';
    if (c == '0') return 0x27;
    if (c == ' ') return 0x2c;
    return -1;
}

static void glide(uint32_t t, int *px, int *py, int x, int y, int ms, int step)
{
    if (step < 1) step = 8;
    int n = ms / step < 1 ? 1 : ms / step;
    for (int i = 1; i <= n; i++)
        act(t + (uint32_t)(i * step), SDL_MOUSEMOTION, 0, *px + (x - *px) * i / n, *py + (y - *py) * i / n);
    *px = x; *py = y;
}

static int act_cmp(const void *a, const void *b)
{
    const Act *p = a, *q = b;
    return p->t != q->t ? (p->t < q->t ? -1 : 1) : p->seq - q->seq;
}

/* the file to a timeline of SDL events (wall ms after the first frame) */
static int load_play(const char *path)
{
    FILE *f = fopen(path, "r");
    if (!f) { perror(path); return -1; }
    char line[512], w[16], txt[400];
    uint32_t t = 0;
    int x = 0, y = 0, px = 0, py = 0, ms, u, hold;
    while (fgets(line, sizeof line, f)) {
        if (line[0] == '#' || sscanf(line, "%15s", w) != 1) continue;
        hold = -1;
        if (!strcmp(w, "wait") && sscanf(line, "%*s %d", &ms) == 1) t += (uint32_t)ms;
        else if (!strcmp(w, "move") && sscanf(line, "%*s %d %d", &x, &y) == 2) {
            act(t, SDL_MOUSEMOTION, 0, x, y); px = x; py = y;
        }
        else if (!strcmp(w, "glide") && sscanf(line, "%*s %d %d %d %d", &x, &y, &ms, &hold) >= 3) {
            glide(t, &px, &py, x, y, ms, hold); t += (uint32_t)ms;
        }
        else if (!strcmp(w, "drift") && sscanf(line, "%*s %d %d %d %d", &x, &y, &ms, &hold) >= 3)
            glide(t, &px, &py, x, y, ms, hold);
        else if ((!strcmp(w, "down") || !strcmp(w, "up")) && sscanf(line, "%*s %15s %d %d", txt, &x, &y) == 3)
            act(t, w[0] == 'd' ? SDL_MOUSEBUTTONDOWN : SDL_MOUSEBUTTONUP, bnum(txt), x, y);
        else if (!strcmp(w, "click") && sscanf(line, "%*s %15s %d %d %d", txt, &x, &y, &hold) >= 3) {
            if (hold < 0) hold = 80;
            act(t, SDL_MOUSEBUTTONDOWN, bnum(txt), x, y);
            t += (uint32_t)hold;
            act(t, SDL_MOUSEBUTTONUP, bnum(txt), x, y);
        }
        else if (!strcmp(w, "key") && sscanf(line, "%*s %x %d", &u, &hold) >= 1) {
            if (hold < 0) hold = 60;
            act(t, SDL_KEYDOWN, u, 0, 0);
            t += (uint32_t)hold;
            act(t, SDL_KEYUP, u, 0, 0);
        }
        else if (!strcmp(w, "type") && sscanf(line, "%*s %399[^\n]", txt) == 1) {
            for (char *c = txt; *c; c++) {
                int sh, k = char_usage(*c, &sh);
                if (k < 0) { fprintf(stderr, "winview: --play: no key for '%c'\n", *c); fclose(f); return -1; }
                if (sh) act(t, SDL_KEYDOWN, SDL_SCANCODE_LSHIFT, 0, 0);
                act(t + 10, SDL_KEYDOWN, k, 0, 0);
                act(t + 70, SDL_KEYUP, k, 0, 0);
                if (sh) act(t + 80, SDL_KEYUP, SDL_SCANCODE_LSHIFT, 0, 0);
                t += 120;
            }
        }
        else if (!strcmp(w, "end")) act(t, 0, 0, 0, 0);
        else { fprintf(stderr, "winview: --play: a line it cannot read: %s", line); fclose(f); return -1; }
    }
    fclose(f);
    qsort(acts, nacts, sizeof *acts, act_cmp);
    return 0;
}

/* push the actions now due into SDL's queue (E goes out directly, after
   the events pushed before it have been sent: the caller polls SDL first) */
static void play_step(void)
{
    uint32_t now = SDL_GetTicks() - play_t0;
    while (pacts < nacts && acts[pacts].t <= now) {
        Act *a = &acts[pacts];
        SDL_Event e;
        memset(&e, 0, sizeof e);
        e.type = (Uint32)a->kind;
        if (a->kind == 0) {
            if (SDL_PeepEvents(NULL, 0, SDL_PEEKEVENT, SDL_FIRSTEVENT, SDL_LASTEVENT) > 0) return;
            send_msg('E', (const uint8_t *)"", 0);
            pacts++;
            continue;
        }
        pacts++;
        switch (a->kind) {
        case SDL_KEYDOWN: case SDL_KEYUP:
            e.key.keysym.scancode = (SDL_Scancode)a->a;
            e.key.state = a->kind == SDL_KEYDOWN ? SDL_PRESSED : SDL_RELEASED;
            break;
        case SDL_MOUSEMOTION: e.motion.x = win_of(a->x, W, 1); e.motion.y = win_of(a->y, H, 0); break;
        default:
            e.button.button = (Uint8)a->a; e.button.x = win_of(a->x, W, 1); e.button.y = win_of(a->y, H, 0);
            e.button.state = a->kind == SDL_MOUSEBUTTONDOWN ? SDL_PRESSED : SDL_RELEASED;
            break;
        }
        SDL_PushEvent(&e);
    }
}

/* a W message: the time of the event that follows (SDL's timestamp, ms) */
static void send_time(uint32_t t)
{
    uint8_t p[4] = {(uint8_t)(t >> 24), (uint8_t)(t >> 16), (uint8_t)(t >> 8), (uint8_t)t};
    send_msg('W', p, 4);
}


int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "use: winview SOCKET [--scale N] [--dump F] [--fake-events] [--frames N] [--play F] [--events F] [--linger MS] [--no-fit] [--text]\n");
        return 2;
    }
    const char *path = argv[1];
    const char *play = NULL;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--scale") && i + 1 < argc) scale = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--dump") && i + 1 < argc) dump = argv[++i];
        else if (!strcmp(argv[i], "--fake-events")) fake = 1;
        else if (!strcmp(argv[i], "--frames") && i + 1 < argc) maxframes = atol(argv[++i]);
        else if (!strcmp(argv[i], "--play") && i + 1 < argc) play = argv[++i];
        else if (!strcmp(argv[i], "--events") && i + 1 < argc) events_path = argv[++i];
        else if (!strcmp(argv[i], "--linger") && i + 1 < argc) linger = atol(argv[++i]);
        else if (!strcmp(argv[i], "--no-fit")) nofit = 1;
        else if (!strcmp(argv[i], "--text")) textmode = 1;
    }
    if (scale < 1) scale = 1;
    if (play && load_play(play)) return 1;
    {
        const char *sl = strrchr(path, '/');
        if (sl && (size_t)(sl - path) < sizeof sockdir) {
            memcpy(sockdir, path, (size_t)(sl - path));
            sockdir[sl - path] = 0;
            if (!sockdir[0]) strcpy(sockdir, "/");
        }
    }
    if (SDL_Init(SDL_INIT_VIDEO)) { fprintf(stderr, "winview: SDL_Init: %s\n", SDL_GetError()); return 1; }
    win = SDL_CreateWindow("winview", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, W * scale, H * scale, SDL_WINDOW_RESIZABLE);
    ren = win ? SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE) : NULL;
    if (!ren) { fprintf(stderr, "winview: SDL window: %s\n", SDL_GetError()); return 1; }
    resize(W, H);
    present();
    if (events_path) load_events();
    /* --text: SDL's text input (the layout, an input method); without it
       none, so an input method does not take the keys (K only, as before) */
    if (textmode) SDL_StartTextInput(); else SDL_StopTextInput();

    lfd = socket(AF_UNIX, SOCK_STREAM, 0);
    struct sockaddr_un a;
    memset(&a, 0, sizeof a);
    a.sun_family = AF_UNIX;
    if (strlen(path) >= sizeof a.sun_path) {
        fprintf(stderr, "winview: the socket path is longer than %zu bytes: use a shorter one\n",
                sizeof a.sun_path - 1);
        return 1;
    }
    strncpy(a.sun_path, path, sizeof a.sun_path - 1);
    unlink(path);
    if (bind(lfd, (struct sockaddr *)&a, sizeof a) || listen(lfd, 1)) { perror(path); return 1; }
    fcntl(lfd, F_SETFL, O_NONBLOCK);
    fprintf(stderr, "winview: listening on %s\n", path);

    int running = 1, bstate = 0;
    while (running) {
        if (cfd < 0) {
            cfd = accept(lfd, NULL, NULL);
            if (cfd >= 0) { fcntl(cfd, F_SETFL, O_NONBLOCK); fprintf(stderr, "winview: a client\n"); }
        }
        if (cfd >= 0) read_client();
        if (fake && !faked && nframes > 0) { push_fake(); faked = 1; }
        if (play && nframes > 0) {
            if (!play_started) { play_t0 = SDL_GetTicks(); play_started = 1; }
            play_step();
        }
        if (events_path && nframes > 0) {
            push_events();
            if (evi == nevs && SDL_GetTicks() - last_frame > (uint32_t)linger) {
                send_msg('Q', (const uint8_t *)"", 0);
                running = 0;
            }
        }
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            uint8_t p[8];
            switch (e.type) {
            case SDL_QUIT: send_msg('Q', p, 0); running = 0; break;
            /* the clipboard bridge: a copy made in another application
               (SDL's update, or the window coming to the front) */
            case SDL_CLIPBOARDUPDATE: clip_offer(0); break;
            case SDL_WINDOWEVENT:
                /* --no-fit: moved to another display, the window asks for
                   the full size again (macOS clamps it where it does not
                   fit); any new size is redrawn in the frame's shape */
                if (nofit && (e.window.event == SDL_WINDOWEVENT_MOVED
#if SDL_VERSION_ATLEAST(2, 0, 18)
                              || e.window.event == SDL_WINDOWEVENT_DISPLAY_CHANGED
#endif
                              )) {
                    int ww, wh;
                    SDL_GetWindowSize(win, &ww, &wh);
                    if (ww < W * scale || wh < H * scale) SDL_SetWindowSize(win, W * scale, H * scale);
                }
                if (e.window.event == SDL_WINDOWEVENT_FOCUS_LOST)
                    composing = 0;      /* --text: an input method's composition ends */
                if (e.window.event == SDL_WINDOWEVENT_SIZE_CHANGED || e.window.event == SDL_WINDOWEVENT_EXPOSED)
                    present();
                if (e.window.event == SDL_WINDOWEVENT_FOCUS_GAINED) clip_offer(0);
                break;
            case SDL_KEYDOWN: case SDL_KEYUP:
                /* Cmd (GUI) keys are the viewer's: Cmd-S saves the frame shown */
                if ((e.key.keysym.mod & KMOD_GUI) || e.key.keysym.scancode == SDL_SCANCODE_LGUI ||
                    e.key.keysym.scancode == SDL_SCANCODE_RGUI) {
                    if (e.type == SDL_KEYDOWN && !e.key.repeat && e.key.keysym.scancode == SDL_SCANCODE_S) {
                        char n[32];
                        snprintf(n, sizeof n, "winview_%d.pbm", ++nsaved);
                        save_shown(n);
                    }
                    /* Cmd-V: the host clipboard to the whiteboard again
                       (the clipboard bridge), even if it was sent before */
                    if (e.type == SDL_KEYDOWN && !e.key.repeat && e.key.keysym.scancode == SDL_SCANCODE_V)
                        clip_offer(1);
                    break;
                }
                key_event(&e.key);
                break;
            case SDL_TEXTEDITING:
                composing = textmode && e.edit.text[0];
                break;
            case SDL_TEXTINPUT:
                text_event(&e.text);
                break;
            case SDL_MOUSEMOTION:
                send_time(e.motion.timestamp);
                put16(p, dot_of(e.motion.x, W, 1));
                put16(p + 2, dot_of(e.motion.y, H, 0));
                send_msg('M', p, 4);
                break;
            case SDL_MOUSEBUTTONDOWN: case SDL_MOUSEBUTTONUP: {
                int b = e.button.button == SDL_BUTTON_LEFT ? 0 : e.button.button == SDL_BUTTON_MIDDLE ? 1
                      : e.button.button == SDL_BUTTON_RIGHT ? 2 : -1;
                if (b < 0) break;
                int down = e.type == SDL_MOUSEBUTTONDOWN;
                bstate = down ? bstate | 1 << b : bstate & ~(1 << b);
                p[0] = (uint8_t)b; p[1] = (uint8_t)down;
                put16(p + 2, dot_of(e.button.x, W, 1));
                put16(p + 4, dot_of(e.button.y, H, 0));
                send_time(e.button.timestamp);
                send_msg('B', p, 6);
                break; }
            }
        }
        if (maxframes && nframes >= maxframes) running = 0;
        SDL_Delay(5);
    }
    if (cfd >= 0) close(cfd);
    unlink(path);
    save_shown("winview_last.pbm");
    SDL_Quit();
    fprintf(stderr, "winview: %ld frames\n", nframes);
    return 0;
}
