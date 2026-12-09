// Charles's dashboard: CrowPanel ESP32-S3 2.13" e-paper (250 x 122), fed by drive.py over USB.
//
// drive.py sends one line every second, and on each button press, space-separated key=value pairs:
//   D v=11.84 pct=72 trip=123.4 odo=4567.8 max=1.83 avg=0.61 move=362 state=ARMED
//     mode=arcade top=1.0 front=45 rear=-1 temp=52 warn=battery_low
// (rear=-1: no reading; warn=-: clear the warning; underscores print as spaces). A key that's
// missing from a line keeps its last value.
// "D state=OFF" means drive.py stopped; the last numbers stay on the screen, which keeps
// its image with the power off too.
//
// Needs Elecrow's e-paper driver from their CrowPanel 2.13" repository: copy EPD.h, EPD.cpp,
// EPD_Init.h, EPD_Init.cpp, EPDfont.h, spi.h and spi.cpp from
// example/arduino/Example Code/2.13_partial_refresh into this folder (build guide, "Flash the display").
// Board: "ESP32S3 Dev Module", USB CDC On Boot: Disabled (the USB-C is a CH340 serial chip).

#include <Arduino.h>
#include "EPD.h"

extern uint8_t ImageBW[ALLSCREEN_BYTES];

#define SCREEN_POWER 7          // e-paper supply switch on this board
#define MIN_REDRAW_MS 1000      // e-paper: at most one partial refresh per second
#define FULL_EVERY 60           // a full (flashing) refresh after this many partial ones, to clear ghosting
#define STALE_MS 15000          // no line for this long: show NO DATA
#define FLASH_EVERY_UPDATE 0    // 1: use Elecrow's own update sequence (flashes white each time)

struct Stats {
  float v = 0, trip = 0, odo = 0, vmax = 0, vavg = 0, top = 0;
  int pct = -1, move = 0, front = -1, rear = -1, temp = -1;
  char state[12] = "WAIT";
  char mode[16] = "";
  char warn[31] = "";         // 30 characters fit across the screen at 16 px
} st;

static char line[256];
static size_t line_len = 0;
static uint32_t last_line_ms = 0, last_draw_ms = 0;
static int partials = 0;
static char shown[512] = "";    // text of the last screen drawn, to skip identical redraws

// ---------- parsing ----------

static void copy_text(char *dst, size_t n, const char *src) {
  size_t i = 0;
  for (; src[i] && i < n - 1; i++) dst[i] = src[i] == '_' ? ' ' : src[i];
  dst[i] = 0;
}

static void parse(char *s) {
  if (s[0] != 'D' || (s[1] != ' ' && s[1] != 0)) return;
  for (char *tok = strtok(s + 1, " "); tok; tok = strtok(nullptr, " ")) {
    char *eq = strchr(tok, '=');
    if (!eq) continue;
    *eq = 0;
    const char *k = tok, *val = eq + 1;
    if (!strcmp(k, "v")) st.v = atof(val);
    else if (!strcmp(k, "pct")) st.pct = atoi(val);
    else if (!strcmp(k, "trip")) st.trip = atof(val);
    else if (!strcmp(k, "odo")) st.odo = atof(val);
    else if (!strcmp(k, "max")) st.vmax = atof(val);
    else if (!strcmp(k, "avg")) st.vavg = atof(val);
    else if (!strcmp(k, "move")) st.move = atoi(val);
    else if (!strcmp(k, "top")) st.top = atof(val);
    else if (!strcmp(k, "front")) st.front = atoi(val);
    else if (!strcmp(k, "rear")) st.rear = atoi(val);
    else if (!strcmp(k, "temp")) st.temp = atoi(val);
    else if (!strcmp(k, "state")) copy_text(st.state, sizeof st.state, val);
    else if (!strcmp(k, "mode")) copy_text(st.mode, sizeof st.mode, val);
    else if (!strcmp(k, "warn")) copy_text(st.warn, sizeof st.warn, strcmp(val, "-") ? val : "");
  }
  last_line_ms = millis();
}

// ---------- drawing ----------

static void text(int x, int y, const char *s, int size) { EPD_ShowString(x, y, s, BLACK, size); }

static void text_right(int xr, int y, const char *s, int size) {
  int w = strlen(s) * size / 2;
  text(xr - w < 0 ? 0 : xr - w, y, s, size);
}

static void fill_rect(int x0, int y0, int x1, int y1) {
  for (int y = y0; y <= y1; y++) EPD_DrawLine(x0, y, x1, y, BLACK);
}

static void fmt_cm(char *out, size_t n, const char *label, int cm) {
  if (cm < 0) snprintf(out, n, "%s --", label);
  else snprintf(out, n, "%s %dcm", label, cm);
}

// Lay the screen out into ImageBW; returns a text summary of it.
static void compose(bool stale, char *summary, size_t n) {
  char a[48], b[48], c[48], d[64], e[48];
  memset(ImageBW, 0x00, ALLSCREEN_BYTES);   // all white

  // top row: battery, state
  snprintf(a, sizeof a, "%.1fV", st.v);
  text(0, 0, a, 24);
  int bx = 66, by = 4, bw = 56, bh = 16;     // battery outline and fill
  EPD_DrawRectangle(bx, by, bx + bw, by + bh, BLACK);
  fill_rect(bx + bw + 1, by + 5, bx + bw + 3, by + bh - 5);
  if (st.pct > 0) fill_rect(bx + 2, by + 2, bx + 2 + (bw - 4) * (st.pct > 100 ? 100 : st.pct) / 100, by + bh - 2);
  snprintf(b, sizeof b, "%d%%", st.pct < 0 ? 0 : st.pct);
  text(bx + bw + 8, 4, b, 16);
  const char *state = stale ? "NO DATA" : st.state;
  text_right(249, 4, state, 16);
  EPD_DrawLine(0, 26, 249, 26, BLACK);

  // trip and odometer
  text(0, 31, "TRIP", 12);
  if (st.trip < 1000) snprintf(c, sizeof c, "%.0fm", st.trip);
  else snprintf(c, sizeof c, "%.2fkm", st.trip / 1000);
  text(0, 44, c, 32);
  text(150, 31, "TOTAL", 12);
  snprintf(d, sizeof d, "%.1fkm", st.odo / 1000);
  text(150, 46, d, 16);
  text(150, 62, st.mode, 12);

  // speeds
  EPD_DrawLine(0, 78, 249, 78, BLACK);
  snprintf(e, sizeof e, "MAX %.2f AVG %.2f m/s", st.vmax, st.vavg);
  text(0, 82, e, 16);
  char lim[16];                             // the top speed set with LB / RB
  snprintf(lim, sizeof lim, "SET %.1f", st.top);
  text_right(249, 82, lim, 16);

  // bottom row: warning, or time moving, distances and Pi temperature
  char f[64];
  if (st.warn[0]) {
    fill_rect(0, 101, 249, 121);
    EPD_ShowString(2, 103, st.warn, WHITE, 16);
    snprintf(f, sizeof f, "!%s", st.warn);
  } else {
    char fr[16], rr[16];
    fmt_cm(fr, sizeof fr, "F", st.front);
    fmt_cm(rr, sizeof rr, "R", st.rear);
    snprintf(f, sizeof f, "%d:%02d %s %s PI %dC", st.move / 60, st.move % 60, fr, rr, st.temp);
    text(0, 104, f, 16);
  }
  snprintf(summary, n, "%s|%s|%s|%s|%s|%s|%s|%s|%s|%s", a, b, state, c, d, st.mode, e, lim, f, stale ? "S" : "");
}

// Back to the start of the controller's RAM before each whole-screen write
static void ram_origin() {
  EPD_WR_REG(0x4E);
  EPD_WR_DATA8(0x00);
  EPD_WR_REG(0x4F);
  EPD_WR_DATA8(0x00);
  EPD_WR_DATA8(0x00);
}

static void write_old_ram() {
  // The controller compares the new image (RAM 0x24) with the old one (0x26) on a partial
  // refresh, so keep 0x26 equal to what is now on the glass.
  ram_origin();
  EPD_WR_REG(0x26);
  for (uint32_t i = 0; i < ALLSCREEN_BYTES; i++) EPD_WR_DATA8(~ImageBW[i]);
}

static void show(bool full) {
#if FLASH_EVERY_UPDATE
  EPD_Init();
  EPD_ALL_Fill(WHITE);
  EPD_Update();
  EPD_Clear_R26H();
  EPD_DisplayImage(ImageBW);
  EPD_PartUpdate();
  EPD_Sleep();
#else
  if (full) {
    EPD_Init();
    ram_origin();
    EPD_DisplayImage(ImageBW);
    EPD_Update();
    write_old_ram();
    partials = 0;
  } else {
    ram_origin();
    EPD_DisplayImage(ImageBW);
    EPD_PartUpdate();
    write_old_ram();
    partials++;
  }
#endif
}

static void redraw(bool force_full) {
  static char summary[512];
  bool stale = last_line_ms == 0 || millis() - last_line_ms > STALE_MS;
  compose(stale, summary, sizeof summary);
  if (!force_full && !strcmp(summary, shown)) return;
  strcpy(shown, summary);
  show(force_full || partials >= FULL_EVERY);
  last_draw_ms = millis();
}

void setup() {
  Serial.setRxBufferSize(1024);   // hold the lines that arrive during a refresh
  Serial.begin(115200);
  pinMode(SCREEN_POWER, OUTPUT);
  digitalWrite(SCREEN_POWER, HIGH);
  delay(50);
  EPD_Init();
  EPD_ALL_Fill(WHITE);
  EPD_Update();
  EPD_Clear_R26H();
  redraw(true);
}

void loop() {
  while (Serial.available()) {
    int ch = Serial.read();
    if (ch == '\n' || ch == '\r') {
      if (line_len) {
        line[line_len] = 0;
        parse(line);
        line_len = 0;
      }
    } else if (line_len < sizeof line - 1) {
      line[line_len++] = (char)ch;
    }
  }
  if (millis() - last_draw_ms >= MIN_REDRAW_MS) redraw(false);
  delay(20);
}
