/**
 * Mac simulator for the Lab 2 Galton board (the group's animation.c).
 *
 * Runs the unchanged animation.c and the drawing half of the group's
 * 2-colour vga16_graphics_v3.c, and shows the 640x480 1-bit frame buffer.
 * The Pico parts are stood in for (see sim_pico.h):
 *
 *   VGA DMA + buffer swap  -> this file, once per frame
 *   rotary encoder         -> arrow keys / mouse wheel (right/up = clockwise)
 *   encoder push switch    -> space bar
 *   core 1                 -> runs its half of the balls when core 0 says "go"
 *   on-board LED           -> red square in the top-right corner
 *
 * Window:    ./run.sh <Digital_Galton_Board folder>
 * Headless:  ./run.sh <folder> --frames 1800 --snapshot shot.bmp --video out.mp4
 *
 * Frame times on screen are the Mac's, not the Pico's.
 */
#include <SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include "sim_pico.h"

// From the group's code
extern unsigned char vga_buffer_0[], vga_buffer_1[];
extern char *current_draw_buffer;
extern int start_flag;
extern volatile int encoder_delta;
extern volatile int core1_first, core1_last;
extern int histogram[];
extern int total_fallen, balls_released, num_balls, mode, bounce_percent;
void animateBalls(int first, int last);
int main_pico(void);        // animation.c's main(), renamed by run.sh

#define W 640
#define H 480
#define NUM_BINS 17

// Stand-in state
volatile uint32_t sim_thunks;
spin_lock_t sim_spin_locks[32];
spi_hw_t sim_spi0;
ioqspi_hw_t sim_ioqspi = { .io = { [1] = { IO_QSPI_GPIO_QSPI_SS_STATUS_OUTTOPAD_BITS } } };
qmi_hw_t sim_qmi;
volatile uint32_t sim_xip_word;
char __end__;                   // linker symbol some test builds print

static bool button_down = false;
static bool led_on = false;
static uint32_t core1_time;
static char (*thread)(struct pt *);

static uint64_t now_us(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000u + (uint64_t)t.tv_nsec / 1000u;
}
// Pico time = 16667 us per frame shown so far (the VGA's 60 Hz), plus
// the Mac's real time since this frame started. So "time since boot"
// and the button's 200 ms debounce act as on the board, while the frame
// times measure the Mac.
static uint64_t frame_base_us, frame_real_start;
uint64_t time_us_64(void) { return frame_base_us + (now_us() - frame_real_start); }
uint32_t time_us_32(void) { return (uint32_t)time_us_64(); }

bool gpio_get(uint pin) { return pin == 4 ? !button_down : true; }   // pressed = LOW
void gpio_put(uint pin, bool value) { if (pin == 25) led_on = value; }

void multicore_fifo_push_blocking(uint32_t v)
{
    (void)v;
    uint32_t start = time_us_32();
    animateBalls(core1_first, core1_last);
    core1_time = time_us_32() - start;
}
uint32_t multicore_fifo_pop_blocking(void) { return core1_time; }

void pt_add_thread(char (*t)(struct pt *)) { thread = t; }

// VGA_COLOR_PIN is blue in the group's header
static const uint8_t ON_RGB[3] = { 0, 0, 255 };

static void toRGB(const unsigned char *buf, uint8_t *rgb)
{
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            int on = (buf[80 * y + x / 8] >> (x % 8)) & 1;
            uint8_t *p = rgb + 3 * (y * W + x);
            p[0] = on ? ON_RGB[0] : 0;
            p[1] = on ? ON_RGB[1] : 0;
            p[2] = on ? ON_RGB[2] : 0;
        }
    // LED stand-in: red square, top right
    if (led_on)
        for (int y = 4; y < 14; y++)
            for (int x = W - 14; x < W - 4; x++) {
                uint8_t *p = rgb + 3 * (y * W + x);
                p[0] = 255; p[1] = 0; p[2] = 0;
            }
}

static void saveBMP(const char *path, const uint8_t *rgb)
{
    SDL_Surface *s = SDL_CreateRGBSurfaceWithFormatFrom((void *)rgb, W, H, 24, 3 * W, SDL_PIXELFORMAT_RGB24);
    SDL_SaveBMP(s, path);
    SDL_FreeSurface(s);
}

static void report(long frame)
{
    long sum = 0, n = 0;
    for (int k = 0; k < NUM_BINS; k++) { n += histogram[k]; sum += (long)k * histogram[k]; }
    double mean = n ? (double)sum / n : 0, var = 0;
    for (int k = 0; k < NUM_BINS; k++) var += histogram[k] * (k - mean) * (k - mean);
    printf("frame %5ld  balls %5d/%d  fallen %7d  thunks %8u  mean bin %.2f  sd %.2f\n",
           frame, balls_released, num_balls, total_fallen, (unsigned)sim_thunks, mean, n ? sqrt(var / n) : 0);
}

static int opt_frames = 0, opt_report = 60, opt_hist = 0;
static const char *opt_snapshot = NULL, *opt_video = NULL;
static char *opt_keys = NULL;      // "frame:key,frame:key" -- scripted input for headless runs

static void scripted(long frame)
{
    for (char *p = opt_keys; p && *p; ) {
        long f = strtol(p, &p, 10);
        if (*p == ':') p++;
        char k = *p; while (*p && *p != ',') p++; if (*p == ',') p++;
        if (f != frame) continue;
        if (k == 'u') encoder_delta += 1;      // knob clockwise
        if (k == 'd') encoder_delta -= 1;      // knob counter-clockwise
        if (k == 'U') encoder_delta += 10;
        if (k == 'D') encoder_delta -= 10;
        if (k == 'b') button_down = true;      // press (released next frame)
    }
}

void sim_run(void)
{
    static uint8_t rgb[W * H * 3];
    static struct pt pt;
    bool headless = opt_frames > 0;
    SDL_Window *win = NULL; SDL_Renderer *ren = NULL; SDL_Texture *tex = NULL;
    FILE *video = NULL;

    if (!headless) {
        SDL_Init(SDL_INIT_VIDEO);
        win = SDL_CreateWindow("Galton board (simulated)", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, W, H, 0);
        ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_PRESENTVSYNC);
        tex = SDL_CreateTexture(ren, SDL_PIXELFORMAT_RGB24, SDL_TEXTUREACCESS_STREAMING, W, H);
    }
    if (opt_video) {
        char cmd[512];
        snprintf(cmd, sizeof cmd, "ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s %dx%d -r 60 -i - "
                 "-c:v libx264 -pix_fmt yuv420p -crf 20 '%s'", W, H, opt_video);
        video = popen(cmd, "w");
    }

    for (long frame = 1; ; frame++) {
        bool was_down = button_down;
        if (!headless) {
            SDL_Event e;
            while (SDL_PollEvent(&e)) {
                if (e.type == SDL_QUIT) goto done;
                if (e.type == SDL_KEYDOWN) {
                    SDL_Keycode k = e.key.keysym.sym;
                    if (k == SDLK_RIGHT || k == SDLK_UP) encoder_delta++;
                    if (k == SDLK_LEFT || k == SDLK_DOWN) encoder_delta--;
                    if (k == SDLK_SPACE) button_down = true;
                    if (k == SDLK_ESCAPE || k == SDLK_q) goto done;
                }
                if (e.type == SDL_KEYUP && e.key.keysym.sym == SDLK_SPACE) button_down = false;
                if (e.type == SDL_MOUSEWHEEL) encoder_delta += e.wheel.y;
            }
        }
        else {
            scripted(frame);
        }

        // VGA DMA: "start drawing" for this frame
        frame_base_us = 10000000ull + (uint64_t)frame * 16667u;   // +10 s of startup blinks
        frame_real_start = now_us();
        start_flag = 1;
        thread(&pt);
        if (headless && was_down) button_down = false;

        // Show the frame that was just drawn, then swap buffers
        toRGB((unsigned char *)current_draw_buffer, rgb);
        if (video) fwrite(rgb, 1, sizeof rgb, video);
        if (!headless) {
            SDL_UpdateTexture(tex, NULL, rgb, 3 * W);
            SDL_RenderCopy(ren, tex, NULL, NULL);
            SDL_RenderPresent(ren);
        }
        current_draw_buffer = (current_draw_buffer == (char *)vga_buffer_0)
                              ? (char *)vga_buffer_1 : (char *)vga_buffer_0;

        if (opt_report && frame % opt_report == 0) report(frame);
        if (headless && frame >= opt_frames) break;
    }
done:
    if (opt_hist) {
        printf("hist");
        for (int k = 0; k < NUM_BINS; k++) printf(" %d", histogram[k]);
        printf("\n");
    }
    if (opt_snapshot) saveBMP(opt_snapshot, rgb);
    if (video) pclose(video);
    if (!headless) SDL_Quit();
    exit(0);
}

int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--frames") && i + 1 < argc) opt_frames = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--snapshot") && i + 1 < argc) opt_snapshot = argv[++i];
        else if (!strcmp(argv[i], "--video") && i + 1 < argc) opt_video = argv[++i];
        else if (!strcmp(argv[i], "--report") && i + 1 < argc) opt_report = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--hist")) opt_hist = 1;
        else if (!strcmp(argv[i], "--keys") && i + 1 < argc) opt_keys = argv[++i];
        else { fprintf(stderr, "unknown option %s\n", argv[i]); return 1; }
    }
    frame_real_start = now_us();
    return main_pico();
}
