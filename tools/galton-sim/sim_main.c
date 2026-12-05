// Mac simulator for Lab 2 programs: the VGA screen is an SDL2 window,
// the rotary encoder is the keyboard / mouse wheel, and the DAC is the
// Mac's speakers. See README.md.
//
// The Pico program's own main() is renamed pico_main() at compile time and
// runs on its own thread (the "Pico"). This file's main() runs the window
// (macOS needs the window on the first thread), and acts like the VGA
// hardware: 60 times a second it shows the finished buffer, swaps buffers,
// and raises the "start drawing" flag.

#include <SDL.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "pico_sim.h"

int pico_main(void);

// ============================================================
// Time
// ============================================================

static struct timespec t_boot;

uint64_t time_us_64(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)(t.tv_sec - t_boot.tv_sec) * 1000000u
         + (uint64_t)((t.tv_nsec - t_boot.tv_nsec) / 1000);
}

void sleep_us(uint64_t us) { usleep((useconds_t)us); }

uint32_t get_rand_32(void) { return arc4random(); }

// ============================================================
// GPIO + encoder
// ============================================================

#define NUM_PINS 48

static volatile bool pin_level[NUM_PINS];
static volatile uint32_t pin_irq_events[NUM_PINS];
static gpio_irq_callback_t irq_callback;

// Pins the "knob" drives. Set when the program turns on an interrupt for a
// falling edge: that pin is taken as encoder A, the next pin up as B
// (the course wiring: A = GP2, B = GP3).
static int enc_a = -1;

// Encoder push switch (Lab 2 wiring: GP4). Space bar presses it.
#define SWITCH_PIN 4

void gpio_init(uint pin) { if (pin < NUM_PINS) pin_level[pin] = false; }
void gpio_set_dir(uint pin, bool out) { (void)pin; (void)out; }
void gpio_put(uint pin, bool v) { if (pin < NUM_PINS) pin_level[pin] = v; }
bool gpio_get(uint pin) { return pin < NUM_PINS ? pin_level[pin] : false; }
void gpio_pull_up(uint pin) { if (pin < NUM_PINS) pin_level[pin] = true; }
void gpio_pull_down(uint pin) { if (pin < NUM_PINS) pin_level[pin] = false; }

void gpio_set_irq_enabled(uint pin, uint32_t events, bool enabled)
{
    if (pin >= NUM_PINS) return;
    if (enabled) pin_irq_events[pin] |= events;
    else         pin_irq_events[pin] &= ~events;
    if (enabled && (events & GPIO_IRQ_EDGE_FALL) && pin != SWITCH_PIN && enc_a < 0)
        enc_a = (int)pin;
}

void gpio_set_irq_enabled_with_callback(uint pin, uint32_t events, bool enabled,
                                        gpio_irq_callback_t cb)
{
    irq_callback = cb;
    gpio_set_irq_enabled(pin, events, enabled);
}

// Change a pin's level and, if the program asked for it, "interrupt" it.
static void drive_pin(int pin, bool level)
{
    if (pin < 0 || pin >= NUM_PINS) return;
    bool old = pin_level[pin];
    pin_level[pin] = level;
    uint32_t ev = 0;
    if (old && !level) ev = GPIO_IRQ_EDGE_FALL;
    if (!old && level) ev = GPIO_IRQ_EDGE_RISE;
    if (ev && (pin_irq_events[pin] & ev) && irq_callback)
        irq_callback((uint)pin, ev);
}

// One click of the knob. On a real PEC11, A falls while B is high for one
// direction and low for the other. A and B rest high (pull-ups).
static void encoder_click(bool clockwise)
{
    if (enc_a < 0) return;
    int b = enc_a + 1;
    pin_level[b] = clockwise;          // B's level when A falls
    drive_pin(enc_a, false);           // A falls -> interrupt
    drive_pin(enc_a, true);            // A back up
    pin_level[b] = true;
}

// ============================================================
// SPI + DMA -> DAC -> speakers
// ============================================================

spi_inst_t sim_spi0, sim_spi1;

#define NUM_DMA 16
#define SYS_CLK_HZ 150000000.0

typedef struct {
    bool claimed;
    dma_channel_config cfg;
    volatile void *write;
    const uint8_t *read;
    uint32_t count;       // transfers left
    bool busy;
    double phase;         // fraction of a sample, for audio pacing
} sim_dma_t;

static sim_dma_t dma[NUM_DMA];
static double dma_timer_hz[4] = { 44100, 44100, 44100, 44100 };
static SDL_AudioDeviceID audio_dev;
static float dac_level_a;   // last value written to DAC channel A, -1..1
static float dac_level_b;

int dma_claim_unused_channel(bool required)
{
    for (int i = 0; i < NUM_DMA; i++)
        if (!dma[i].claimed) { dma[i].claimed = true; return i; }
    if (required) { fprintf(stderr, "sim: out of DMA channels\n"); exit(1); }
    return -1;
}

dma_channel_config dma_channel_get_default_config(uint ch)
{
    dma_channel_config c = { DMA_SIZE_32, 0x3f, (int)ch };
    return c;
}

void dma_timer_set_fraction(uint timer, uint16_t num, uint16_t den)
{
    if (timer < 4 && den) dma_timer_hz[timer] = SYS_CLK_HZ * num / den;
}

static bool is_dac(sim_dma_t *d)
{
    return d->write == &sim_spi0.hw.dr || d->write == &sim_spi1.hw.dr;
}

static void lock(void)   { if (audio_dev) SDL_LockAudioDevice(audio_dev); }
static void unlock(void) { if (audio_dev) SDL_UnlockAudioDevice(audio_dev); }

void dma_channel_configure(uint ch, const dma_channel_config *c, volatile void *write,
                           const volatile void *read, uint32_t count, bool trigger)
{
    if (ch >= NUM_DMA) return;
    lock();
    dma[ch].cfg = *c;
    dma[ch].write = write;
    dma[ch].read = (const uint8_t *)read;
    dma[ch].count = count;
    dma[ch].busy = trigger && count;
    dma[ch].phase = 0;
    unlock();
}

void dma_channel_set_read_addr(uint ch, const volatile void *read, bool trigger)
{
    if (ch >= NUM_DMA) return;
    lock();
    dma[ch].read = (const uint8_t *)read;
    if (trigger) dma[ch].busy = dma[ch].count > 0;
    unlock();
}

void dma_channel_set_trans_count(uint ch, uint32_t count, bool trigger)
{
    if (ch >= NUM_DMA) return;
    lock();
    dma[ch].count = count;
    if (trigger) dma[ch].busy = count > 0;
    unlock();
}

void dma_channel_start(uint ch)
{
    if (ch >= NUM_DMA) return;
    lock();
    dma[ch].busy = dma[ch].count > 0;
    unlock();
}

void dma_start_channel_mask(uint32_t mask)
{
    for (uint i = 0; i < NUM_DMA; i++)
        if (mask & (1u << i)) dma_channel_start(i);
}

void dma_channel_abort(uint ch)
{
    if (ch >= NUM_DMA) return;
    lock();
    dma[ch].busy = false;
    unlock();
}

bool dma_channel_is_busy(uint ch) { return ch < NUM_DMA && dma[ch].busy; }

// MCP4822 word: bit 15 = channel (0 = A), bits 11..0 = level.
static void dac_write(uint16_t word)
{
    float v = ((float)(word & 0x0fff) - 2048.0f) / 2048.0f;
    if (word & 0x8000) dac_level_b = v;
    else               dac_level_a = v;
}

void spi_write16_blocking(spi_inst_t *s, const uint16_t *src, size_t len)
{
    (void)s;
    lock();
    for (size_t i = 0; i < len; i++) dac_write(src[i]);
    unlock();
}

// Runs on SDL's audio thread. Steps every DAC-bound DMA channel forward at
// its pacing timer's rate and sends DAC channel A to the speakers.
static int audio_rate;

static void audio_callback(void *u, Uint8 *stream, int len)
{
    (void)u;
    float *out = (float *)stream;
    int n = len / (int)sizeof(float);
    for (int i = 0; i < n; i++) {
        for (int c = 0; c < NUM_DMA; c++) {
            sim_dma_t *d = &dma[c];
            if (!d->busy || !is_dac(d)) continue;
            double hz = d->cfg.dreq >= 0x3b && d->cfg.dreq <= 0x3e
                      ? dma_timer_hz[d->cfg.dreq - 0x3b] : 44100;
            d->phase += hz / audio_rate;
            while (d->phase >= 1.0 && d->busy) {
                d->phase -= 1.0;
                dac_write(*(const uint16_t *)d->read);
                d->read += 2;
                if (--d->count == 0) d->busy = false;
            }
        }
        out[i] = dac_level_a * 0.5f;
    }
}

// ============================================================
// VGA
// ============================================================
//
// The drawing code is the real vga16_graphics_v3.c. The build strips its
// initVGA() (which sets up PIO and DMA) and draw_start_signal(); these
// replace them.

#define VGA_BUFFER_COUNT 153600
extern unsigned char vga_buffer_0[VGA_BUFFER_COUNT];
extern unsigned char vga_buffer_1[VGA_BUFFER_COUNT];
extern char *current_draw_buffer;
extern int buffer_type;

static atomic_int frame_ready;

void initVGA(void)
{
    current_draw_buffer = (char *)vga_buffer_0;
    buffer_type = 1;   // double buffered, 60 fps
}

int draw_start_signal(void)
{
    if (atomic_exchange(&frame_ready, 0)) return 1;
    usleep(100);       // the Pico would spin here; spare the Mac's CPU
    return 0;
}

// 4-bit colour: bit 0 = low green (470 ohm), bit 1 = high green (330 ohm),
// bit 2 = blue, bit 3 = red.
static uint32_t palette[16];

static void build_palette(void)
{
    for (int c = 0; c < 16; c++) {
        int g = ((c & 1) ? 105 : 0) + ((c & 2) ? 150 : 0);
        int b = (c & 4) ? 255 : 0;
        int r = (c & 8) ? 255 : 0;
        palette[c] = 0xff000000u | (uint32_t)(r << 16) | (uint32_t)(g << 8) | (uint32_t)b;
    }
}

static void *pico_thread(void *arg)
{
    (void)arg;
    pico_main();
    fprintf(stderr, "sim: the program's main() returned\n");
    return NULL;
}

int main(int argc, char **argv)
{
    (void)argc; (void)argv;
    clock_gettime(CLOCK_MONOTONIC, &t_boot);
    build_palette();

    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO) != 0) {
        fprintf(stderr, "SDL_Init: %s\n", SDL_GetError());
        return 1;
    }
    SDL_Window *win = SDL_CreateWindow("Lab 2 sim  |  arrows / wheel = knob, space = button, Esc = quit",
        SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, 1280, 960,
        SDL_WINDOW_RESIZABLE | SDL_WINDOW_ALLOW_HIGHDPI);
    SDL_Renderer *ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_ACCELERATED);
    SDL_RenderSetLogicalSize(ren, 640, 480);
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "0");
    SDL_Texture *tex = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888,
                                         SDL_TEXTUREACCESS_STREAMING, 640, 480);

    SDL_AudioSpec want = {0}, have;
    want.freq = 44100;
    want.format = AUDIO_F32SYS;
    want.channels = 1;
    want.samples = 512;
    want.callback = audio_callback;
    audio_dev = SDL_OpenAudioDevice(NULL, 0, &want, &have, 0);
    if (audio_dev) { audio_rate = have.freq; SDL_PauseAudioDevice(audio_dev, 0); }
    else fprintf(stderr, "sim: no audio (%s)\n", SDL_GetError());

    // Encoder pins and the button rest high until the program says otherwise.
    for (int i = 0; i < NUM_PINS; i++) pin_level[i] = true;

    pthread_t pico;
    pthread_create(&pico, NULL, pico_thread, NULL);

    static uint32_t pixels[640 * 480];
    const uint64_t frame_us = 16683;   // 59.94 Hz, like 640x480 VGA
    uint64_t next = time_us_64() + frame_us;
    const char *snap_file = getenv("SIM_SNAPSHOT");
    uint64_t snap_at = (uint64_t)(atof(getenv("SIM_SECONDS") ? getenv("SIM_SECONDS") : "5") * 1e6);

    for (;;) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT) goto done;
            if (e.type == SDL_KEYDOWN) {
                switch (e.key.keysym.sym) {
                case SDLK_ESCAPE: case SDLK_q: goto done;
                case SDLK_RIGHT: case SDLK_UP:   encoder_click(true);  break;
                case SDLK_LEFT:  case SDLK_DOWN: encoder_click(false); break;
                case SDLK_SPACE: if (!e.key.repeat) drive_pin(SWITCH_PIN, false); break;
                }
            }
            if (e.type == SDL_KEYUP && e.key.keysym.sym == SDLK_SPACE)
                drive_pin(SWITCH_PIN, true);
            if (e.type == SDL_MOUSEWHEEL) {
                int steps = e.wheel.y;
                for (; steps > 0; steps--) encoder_click(true);
                for (; steps < 0; steps++) encoder_click(false);
            }
        }

        uint64_t now = time_us_64();
        if (now < next) { usleep((useconds_t)(next - now)); continue; }
        next += frame_us;
        if (now > next + frame_us * 4) next = now + frame_us;

        // End of a VGA frame: show what was drawn, swap buffers, tell the
        // program to draw the next one. Same as DOUBLE_BUFFER_60 on the Pico.
        const unsigned char *shown = (const unsigned char *)current_draw_buffer;
        current_draw_buffer = (char *)(shown == vga_buffer_0 ? vga_buffer_1 : vga_buffer_0);
        atomic_store(&frame_ready, 1);

        for (int i = 0; i < VGA_BUFFER_COUNT; i++) {
            pixels[2 * i]     = palette[shown[i] & 0x0f];
            pixels[2 * i + 1] = palette[shown[i] >> 4];
        }
        SDL_UpdateTexture(tex, NULL, pixels, 640 * sizeof(uint32_t));
        SDL_RenderClear(ren);
        SDL_RenderCopy(ren, tex, NULL, NULL);
        SDL_RenderPresent(ren);

        // SIM_SNAPSHOT=file.bmp SIM_SECONDS=n: save the screen after n
        // seconds and quit (for checking the program without watching it).
        if (snap_file && time_us_64() > snap_at) {
            SDL_Surface *s = SDL_CreateRGBSurfaceWithFormatFrom(pixels, 640, 480, 32,
                                 640 * 4, SDL_PIXELFORMAT_ARGB8888);
            SDL_SaveBMP(s, snap_file);
            SDL_FreeSurface(s);
            goto done;
        }
    }

done:
    if (audio_dev) SDL_CloseAudioDevice(audio_dev);
    SDL_Quit();
    exit(0);
}
