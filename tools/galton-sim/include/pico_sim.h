// Stand-ins for the Pico SDK, so a Lab 2 program compiles and runs on a Mac.
//
// Every "hardware/..." and "pico/..." header in this folder just includes
// this file. Most calls do nothing. The ones that matter are real:
//   - time_us_32/64   -> the Mac's clock
//   - GPIO interrupt  -> the arrow keys / mouse wheel turn the "encoder"
//   - DMA to the SPI DAC -> plays the samples through the Mac's speakers
//   - get_rand_32     -> the Mac's random numbers
// The VGA screen is handled in sim_main.c.
#ifndef PICO_SIM_H
#define PICO_SIM_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>

typedef unsigned int uint;

#define __not_in_flash_func(f) f
#define __time_critical_func(f) f

// ---- time ----
uint64_t time_us_64(void);
static inline uint32_t time_us_32(void) { return (uint32_t)time_us_64(); }
void sleep_us(uint64_t us);
static inline void sleep_ms(uint32_t ms) { sleep_us((uint64_t)ms * 1000); }
static inline void busy_wait_us(uint64_t us) { sleep_us(us); }

// ---- clocks, stdio, cores ----
static inline bool set_sys_clock_khz(uint32_t khz, bool required) { (void)khz; (void)required; return true; }
static inline bool stdio_init_all(void) { return true; }
static inline uint get_core_num(void) { return 0; }
uint32_t get_rand_32(void);

// ---- GPIO ----
#define GPIO_IN  false
#define GPIO_OUT true
#define GPIO_IRQ_LEVEL_LOW  0x1u
#define GPIO_IRQ_LEVEL_HIGH 0x2u
#define GPIO_IRQ_EDGE_FALL  0x4u
#define GPIO_IRQ_EDGE_RISE  0x8u
enum gpio_function { GPIO_FUNC_SPI = 1, GPIO_FUNC_UART = 2, GPIO_FUNC_PWM = 4,
                     GPIO_FUNC_SIO = 5, GPIO_FUNC_PIO0 = 6, GPIO_FUNC_NULL = 0x1f };
typedef void (*gpio_irq_callback_t)(uint gpio, uint32_t events);

void gpio_init(uint pin);
void gpio_set_dir(uint pin, bool out);
void gpio_put(uint pin, bool value);
bool gpio_get(uint pin);
void gpio_pull_up(uint pin);
void gpio_pull_down(uint pin);
static inline void gpio_set_function(uint pin, enum gpio_function f) { (void)pin; (void)f; }
void gpio_set_irq_enabled_with_callback(uint pin, uint32_t events, bool enabled, gpio_irq_callback_t cb);
void gpio_set_irq_enabled(uint pin, uint32_t events, bool enabled);

// ---- SPI (only the data register is used, by DMA) ----
typedef struct { volatile uint32_t dr; } spi_hw_t;
typedef struct { spi_hw_t hw; } spi_inst_t;
extern spi_inst_t sim_spi0, sim_spi1;
#define spi0 (&sim_spi0)
#define spi1 (&sim_spi1)
#define SPI_MSB_FIRST 1
#define SPI_CPOL_0 0
#define SPI_CPHA_0 0
static inline spi_hw_t *spi_get_hw(spi_inst_t *s) { return &s->hw; }
static inline uint spi_init(spi_inst_t *s, uint baud) { (void)s; return baud; }
static inline void spi_set_format(spi_inst_t *s, uint bits, int cpol, int cpha, int order)
{ (void)s; (void)bits; (void)cpol; (void)cpha; (void)order; }
void spi_write16_blocking(spi_inst_t *s, const uint16_t *src, size_t len);

// ---- DMA ----
enum dma_channel_transfer_size { DMA_SIZE_8 = 0, DMA_SIZE_16 = 1, DMA_SIZE_32 = 2 };
typedef struct { uint size; uint dreq; int chain_to; } dma_channel_config;
#define DREQ_PIO0_TX2 2
int  dma_claim_unused_channel(bool required);
dma_channel_config dma_channel_get_default_config(uint ch);
static inline void channel_config_set_transfer_data_size(dma_channel_config *c, enum dma_channel_transfer_size s) { c->size = s; }
static inline void channel_config_set_read_increment(dma_channel_config *c, bool b) { (void)c; (void)b; }
static inline void channel_config_set_write_increment(dma_channel_config *c, bool b) { (void)c; (void)b; }
static inline void channel_config_set_dreq(dma_channel_config *c, uint d) { c->dreq = d; }
static inline void channel_config_set_chain_to(dma_channel_config *c, uint ch) { c->chain_to = (int)ch; }
static inline void channel_config_set_ring(dma_channel_config *c, bool w, uint bits) { (void)c; (void)w; (void)bits; }
static inline void channel_config_set_high_priority(dma_channel_config *c, bool b) { (void)c; (void)b; }
void dma_timer_set_fraction(uint timer, uint16_t numerator, uint16_t denominator);
void dma_channel_configure(uint ch, const dma_channel_config *c, volatile void *write_addr,
                           const volatile void *read_addr, uint32_t count, bool trigger);
void dma_channel_set_read_addr(uint ch, const volatile void *read_addr, bool trigger);
void dma_channel_set_trans_count(uint ch, uint32_t count, bool trigger);
void dma_channel_start(uint ch);
void dma_start_channel_mask(uint32_t mask);
void dma_channel_abort(uint ch);
bool dma_channel_is_busy(uint ch);

// ---- things the protothreads header refers to ----
typedef struct { int dummy; } semaphore_t;
typedef struct { int dummy; } mutex_t;
static inline bool sem_try_acquire(semaphore_t *s) { (void)s; return true; }
static inline bool sem_release(semaphore_t *s) { (void)s; return true; }
static inline void sem_init(semaphore_t *s, int a, int b) { (void)s; (void)a; (void)b; }
static inline bool mutex_try_enter(mutex_t *m, uint32_t *o) { (void)m; (void)o; return true; }
static inline void mutex_exit(mutex_t *m) { (void)m; }
static inline void mutex_init(mutex_t *m) { (void)m; }
static inline bool multicore_fifo_wready(void) { return true; }
static inline bool multicore_fifo_rvalid(void) { return false; }
static inline void multicore_fifo_push_blocking(uint32_t d) { (void)d; }
static inline uint32_t multicore_fifo_pop_blocking(void) { return 0; }
static inline void multicore_fifo_drain(void) {}
static inline void multicore_launch_core1(void (*f)(void)) { (void)f; }
static inline void multicore_reset_core1(void) {}
#define uart0 ((void *)0)
#define uart1 ((void *)1)
static inline bool uart_is_readable(void *u) { (void)u; return false; }
static inline bool uart_is_writable(void *u) { (void)u; return true; }
static inline char uart_getc(void *u) { (void)u; return 0; }
static inline void uart_putc(void *u, char c) { (void)u; putchar(c); }

#endif
