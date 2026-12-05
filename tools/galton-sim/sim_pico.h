/**
 * Mac stand-ins for the Pico SDK calls that animation.c uses.
 *
 * Every Pico header that animation.c includes (pico/stdlib.h,
 * hardware/dma.h, pt_cornell_rp2040_v1_4.h, ...) is a one-line file in
 * stubs/ that includes this one. Hardware calls do nothing, except:
 *   - time_us_32 / time_us_64 read the Mac's clock
 *   - the core 1 FIFO runs core 1's half of the balls (see sim_main.c)
 *   - starting the thunk DMA counts a thunk
 *   - gpio_get(BUTTON) reads the space bar
 *   - protothreads are cut down to what animation.c needs
 */
#ifndef SIM_PICO_H
#define SIM_PICO_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

typedef unsigned int uint;

// ---- time ----
uint32_t time_us_32(void);
uint64_t time_us_64(void);
static inline void sleep_ms(uint32_t ms) { (void)ms; }       // skip the startup blinks
static inline void busy_wait_us(uint32_t us) { (void)us; }
static inline void tight_loop_contents(void) {}

// ---- random (pico_rand; the final code uses rand() instead) ----
#include <stdlib.h>
static inline uint32_t get_rand_32(void) { return (uint32_t)rand(); }

// ---- clocks, voltage, stdio ----
#define clk_sys 0
static inline uint32_t clock_get_hz(int clk) { (void)clk; return 300000000u; }
static inline bool set_sys_clock_khz(uint32_t khz, bool req) { (void)khz; (void)req; return true; }
#define VREG_VOLTAGE_1_30 0
static inline void vreg_set_voltage(int v) { (void)v; }
static inline bool stdio_init_all(void) { return true; }

// ---- GPIO ----
#define GPIO_IN  0
#define GPIO_OUT 1
#define GPIO_IRQ_EDGE_FALL 4
#define GPIO_FUNC_SPI 1
#define PICO_DEFAULT_LED_PIN 25
typedef void (*gpio_irq_callback_t)(uint gpio, uint32_t events);
bool gpio_get(uint pin);
void gpio_put(uint pin, bool value);
static inline void gpio_init(uint pin) { (void)pin; }
static inline void gpio_set_dir(uint pin, bool out) { (void)pin; (void)out; }
static inline void gpio_pull_up(uint pin) { (void)pin; }
static inline void gpio_set_function(uint pin, int fn) { (void)pin; (void)fn; }
static inline void gpio_set_irq_enabled_with_callback(uint pin, uint32_t ev, bool en, gpio_irq_callback_t cb)
    { (void)pin; (void)ev; (void)en; (void)cb; }

// ---- interrupts and spinlocks ----
static inline uint32_t save_and_disable_interrupts(void) { return 0; }
static inline void restore_interrupts(uint32_t s) { (void)s; }
typedef volatile uint32_t spin_lock_t;
extern spin_lock_t sim_spin_locks[32];
static inline int spin_lock_claim_unused(bool req) { (void)req; static int n; return n++; }
static inline spin_lock_t *spin_lock_init(int n) { return &sim_spin_locks[n]; }
static inline uint32_t spin_lock_blocking(spin_lock_t *l) { (void)l; return 0; }
static inline void spin_unlock(spin_lock_t *l, uint32_t s) { (void)l; (void)s; }
static inline void spin_lock_unsafe_blocking(spin_lock_t *l) { (void)l; }
static inline void spin_unlock_unsafe(spin_lock_t *l) { (void)l; }

// ---- SPI ----
#define SPI_MSB_FIRST 1
typedef struct { volatile uint32_t dr; } spi_hw_t;
extern spi_hw_t sim_spi0;
#define spi0 (&sim_spi0)
#define spi_get_hw(s) (s)
static inline uint spi_init(spi_hw_t *s, uint baud) { (void)s; return baud; }
static inline void spi_set_format(spi_hw_t *s, int bits, int cpol, int cpha, int order)
    { (void)s; (void)bits; (void)cpol; (void)cpha; (void)order; }

// ---- DMA ----
#define DMA_SIZE_16 1
typedef struct { int unused; } dma_channel_config;
static inline int dma_claim_unused_channel(bool req) { (void)req; return 0; }
static inline dma_channel_config dma_channel_get_default_config(int ch) { (void)ch; dma_channel_config c = {0}; return c; }
static inline void channel_config_set_transfer_data_size(dma_channel_config *c, int s) { (void)c; (void)s; }
static inline void channel_config_set_read_increment(dma_channel_config *c, bool b) { (void)c; (void)b; }
static inline void channel_config_set_write_increment(dma_channel_config *c, bool b) { (void)c; (void)b; }
static inline void channel_config_set_dreq(dma_channel_config *c, int d) { (void)c; (void)d; }
static inline void dma_timer_set_fraction(int t, uint16_t x, uint16_t y) { (void)t; (void)x; (void)y; }
static inline void dma_channel_configure(int ch, dma_channel_config *c, volatile void *w, const volatile void *r, uint n, bool go)
    { (void)ch; (void)c; (void)w; (void)r; (void)n; (void)go; }
static inline void dma_channel_abort(int ch) { (void)ch; }
static inline void dma_channel_set_read_addr(int ch, const volatile void *r, bool go) { (void)ch; (void)r; (void)go; }
extern volatile uint32_t sim_thunks;
static inline void dma_channel_set_trans_count(int ch, uint n, bool go) { (void)ch; (void)n; if (go) sim_thunks++; }

// ---- both cores ----
// Core 1 never really starts. When core 0 pushes "go", sim_main.c runs
// core 1's half of the balls right away; the pop returns how long it took.
static inline void multicore_reset_core1(void) {}
static inline void multicore_launch_core1(void (*entry)(void)) { (void)entry; }
void multicore_fifo_push_blocking(uint32_t v);
uint32_t multicore_fifo_pop_blocking(void);

// ---- flash timing registers (overclock) ----
#define __no_inline_not_in_flash_func(f) f
#define __scratch_x(s)
typedef struct { struct { volatile uint32_t status; } io[6]; } ioqspi_hw_t;
typedef struct { struct { volatile uint32_t timing; } m[2]; } qmi_hw_t;
extern ioqspi_hw_t sim_ioqspi;
extern qmi_hw_t sim_qmi;
extern volatile uint32_t sim_xip_word;
#define ioqspi_hw (&sim_ioqspi)
#define qmi_hw (&sim_qmi)
#define IO_QSPI_GPIO_QSPI_SS_STATUS_OUTTOPAD_BITS 0x200u
#define QMI_M0_TIMING_COOLDOWN_LSB 30
#define QMI_M0_TIMING_PAGEBREAK_LSB 28
#define QMI_M0_TIMING_MIN_DESELECT_LSB 12
#define QMI_M0_TIMING_RXDELAY_LSB 8
#define QMI_M0_TIMING_CLKDIV_LSB 0
#define XIP_NOCACHE_NOALLOC_BASE ((uintptr_t)&sim_xip_word)

// ---- protothreads (just what animation.c uses) ----
struct pt { int lc; };
#define PT_THREAD(name_args) char name_args
#define PT_BEGIN(pt) switch ((pt)->lc) { case 0:
#define PT_YIELD_UNTIL(pt, cond) \
    do { (pt)->lc = __LINE__; case __LINE__: if (!(cond)) return 0; } while (0)
#define PT_END(pt) } (pt)->lc = 0; return 3;
void pt_add_thread(char (*thread)(struct pt *));
void sim_run(void);
#define pt_schedule_start sim_run()

#endif
