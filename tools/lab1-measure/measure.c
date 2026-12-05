/*
 * MEASUREMENT BUILD of Lab1_Birdsong/birdsong.c, for the report's Results.
 * Not the submitted code. Identical behaviour, plus lines marked MEASURE:
 *   - USB serial output (CMakeLists.txt), so the Mac can read it
 *   - the CPU cycle counter (DWT CYCCNT) read at ISR entry and exit, i.e. the
 *     same span the GPIO 2 pulse covers, split into tone-on and tone-off
 *   - timestamps on recording start/stop and playback start/stop
 *   - a status line every 250 ms and a dump of each finished recording
 * AI-generated (Claude) for measurement only.
 */
/**
* V. Hunter Adams
* DDS of sine wave on MCP4822 DAC w/ ISR
*
* Modified example code from Raspberry Pi
* Copyright (c) 2020 Raspberry Pi (Trading) Ltd.
*
* SPDX-License-Identifier: BSD-3-Clause
*
  GPIO 5 (pin 7) Chip select
  GPIO 6 (pin 9) SCK/spi0_sclk
  GPIO 7 (pin 10) MOSI/spi0_tx
  GPIO 2 (pin 4) GPIO output for timing ISR
  3.3v (pin 36) -> VCC on DAC
  GND (pin 3)  -> GND on DAC
*/


#include <stdio.h>
#include <math.h>
#include "pico/stdlib.h"
#include "hardware/timer.h"
#include "hardware/irq.h"
#include "hardware/spi.h"


#include "hardware/gpio.h"
#include "hardware/adc.h"
#include <string.h>
#include "stdlib.h"


#include "hardware/sync.h"
#include "hardware/clocks.h"


#include "pt_cornell_rp2040_v1_4.h"






// Low-level alarm infrastructure we'll be using
#define ALARM_NUM 0
#define ALARM_IRQ timer_hardware_alarm_get_irq_num(timer_hw, ALARM_NUM)


//DDS parameters
#define two32 4294967296.0 // 2^32
#define Fs 50000
#define DELAY 20 // 1/Fs (in microseconds)
// the DDS units:
volatile unsigned int phase_accum_main;
volatile unsigned int phase_incr_main;


// turn on/off the tone. Starts true: the spec says the system boots in
// tone generator mode, and key 0 is what silences it.
volatile bool tone = true;


// SPI data
uint16_t DAC_data ; // output value


//DAC parameters
// A-channel, 1x, active
#define DAC_config_chan_A 0b0011000000000000
// B-channel, 1x, active
#define DAC_config_chan_B 0b1011000000000000


//SPI configurations
#define PIN_MISO 4
#define PIN_CS   5
#define PIN_SCK  6
#define PIN_MOSI 7
#define SPI_PORT spi0


//GPIO for timing the ISR
#define ISR_GPIO 2


// DDS sine table
#define sine_table_size 256
volatile int sin_table[sine_table_size] ;


// compose mode
#define MAX_COMPOSE_KEYS 10
bool compose_mode = false;
int compose_sequence[MAX_COMPOSE_KEYS];
int compose_length = 0;
int compose_index = 0;
bool compose_playing = false;


// BEGIN AI-GENERATED CODE
// 0 to ~10 kHz, raw ADC reading runs 0-4095, stretch it before it becomes a phase increment.
// Recording and playback both call this
#define MAX_FREQ_HZ 10000.0f
static inline unsigned int adc_to_phase_incr(unsigned int adc) {
   float freq = ((float)adc * MAX_FREQ_HZ) / 4095.0f ;
   return (unsigned int)(((double)freq * two32) / Fs) ;
}
// END AI-GENERATED CODE


// Keys are numbered 1-9, so index N holds key N and slot 0 is simply unused.
// Sizing these [9] would overflow on key 9.
#define NUM_RECORD_KEYS 10
#define MAX_SAMPLES 1000      // 1000 / 100 Hz = 10 seconds per key


uint16_t recordings[NUM_RECORD_KEYS][MAX_SAMPLES];
uint16_t record_length[NUM_RECORD_KEYS];


bool record_mode = false;
bool recording = false;
bool playing = false;


int record_key = -1;

// MEASURE: Cortex-M33 debug cycle counter, counts CPU clocks (150 MHz)
#define DEMCR      (*(volatile uint32_t *)0xE000EDFC)
#define DWT_CTRL   (*(volatile uint32_t *)0xE0001000)
#define DWT_CYCCNT (*(volatile uint32_t *)0xE0001004)
volatile uint32_t isr_n[2], isr_sum[2], isr_min[2] = {~0u, ~0u}, isr_max[2];
volatile uint32_t per_n, per_sum, per_min = ~0u, per_max, last_entry;
volatile uint64_t rec_t0, play_t0;


// Alarm ISR
static void alarm_irq(void) {


   // Assert a GPIO when we enter the interrupt
   gpio_put(ISR_GPIO, 1) ;
   uint32_t t_in = DWT_CYCCNT ;                              // MEASURE
   if (last_entry) { uint32_t p = t_in - last_entry ;       // MEASURE: period
       per_n++; per_sum += p; if (p < per_min) per_min = p; if (p > per_max) per_max = p; }
   last_entry = t_in ;                                      // MEASURE
   int which = tone ? 1 : 0 ;                               // MEASURE


   // Clear the alarm irq
   hw_clear_bits(&timer_hw->intr, 1u << ALARM_NUM);


   // Reset the alarm register
   timer_hw->alarm[ALARM_NUM] = timer_hw->timerawl + DELAY ;


   if (tone) {
       // DDS phase and sine table lookup
       phase_accum_main += phase_incr_main  ;
       DAC_data = (DAC_config_chan_B | ((sin_table[phase_accum_main>>24] + 2048) & 0xffff))  ;


       // Perform an SPI transaction
       spi_write16_blocking(SPI_PORT, &DAC_data, 1) ;
   } else {
       // Tone off: hold the DAC at mid-scale. The wave is centred on 2048,
       // so stopping there is silent without a full-scale step and its click.
       DAC_data = (DAC_config_chan_B | 2048) ;
       spi_write16_blocking(SPI_PORT, &DAC_data, 1) ;
   }

   uint32_t d = DWT_CYCCNT - t_in ;                          // MEASURE: width
   isr_n[which]++; isr_sum[which] += d;
   if (d < isr_min[which]) isr_min[which] = d;
   if (d > isr_max[which]) isr_max[which] = d;
   // De-assert the GPIO when we leave the interrupt
   gpio_put(ISR_GPIO, 0) ;


}


// ==========================================
// === protothreads globals
// ==========================================
// protothreads header


#define LED_PIN 25
#define ADC_PIN 26
#define ADC_MUX 0


// ==================================================
// === toggle25 thread
// ==================================================
//
static PT_THREAD (protothread_toggle25(struct pt *pt))
{
   PT_BEGIN(pt);


   static unsigned int adc_val ;


     while(1) {
       // Read the ADC
       adc_val = adc_read() ;


       if (!playing) {
           phase_incr_main = adc_to_phase_incr(adc_val) ;
       }
       // Print the value
       // printf("ADC value: %d\n", adc_val) ;


       // record
       if (recording && record_key >= 0) {
           if (record_length[record_key] < MAX_SAMPLES) {
               recordings[record_key][record_length[record_key]] = adc_val;
               record_length[record_key]++;
           } else {
               recording = false; // stop recording if max samples reached
           }
       }
       // Yield
       PT_YIELD_usec(10000) ; // 10 ms -> this thread runs at 100 Hz
     } // END WHILE(1)
     // every thread ends with PT_END(pt);
     PT_END(pt);
} // end blink thread


//playback thread
static PT_THREAD (protothread_playback(struct pt *pt))
{
   PT_BEGIN(pt);


   static int sample;
   static int play_key;
   static unsigned int playback_adc;


   while(1) {


       if (playing && record_key >= 0) {


           play_key = record_key;
           play_t0 = time_us_64();                           // MEASURE


           for (sample = 0;
                playing && sample < record_length[play_key];
                sample++) {


               playback_adc = recordings[play_key][sample];


               phase_incr_main = adc_to_phase_incr(playback_adc);


               PT_YIELD_usec(1000);
           }


           printf("PLAYBACK key=%d samples=%d dur_us=%llu\n", play_key,  // MEASURE
                  sample, time_us_64() - play_t0);
           playing = false;
       }


       if (compose_playing){
           play_t0 = time_us_64();                           // MEASURE
           while (compose_index < compose_length){
               play_key = compose_sequence[compose_index];


               for (sample = 0;
                    sample < record_length[play_key];
                    sample++) {


                   playback_adc = recordings[play_key][sample];


                   phase_incr_main = adc_to_phase_incr(playback_adc);


                   PT_YIELD_usec(1000);
               }


               compose_index++;
           }


           printf("COMPOSE_PLAYBACK keys=%d dur_us=%llu\n", compose_length, // MEASURE
                  time_us_64() - play_t0);
           compose_playing = false;
       }


       PT_YIELD_usec(1000);
   }
     // every thread ends with PT_END(pt);
     PT_END(pt);
}




// Keypad pin configurations
#define BASE_KEYPAD_PIN 9
#define KEYROWS         4
#define NUMKEYS         12


unsigned int keycodes[NUMKEYS] = {      0x57, 0x6E, 0x5E, 0x3E, 0x6D,
                                       0x5D, 0x3D, 0x6B, 0x5B, 0x3B,
                                       0x67, 0x37} ;
unsigned int scancodes[KEYROWS] = {   0xE, 0xD, 0xB, 0x7} ;
unsigned int button = 0x70 ;




#define NOT_PRESSED       0
#define MAYBE_PRESSED     1
#define PRESSED           2
#define MAYBE_NOT_PRESSED 3


// This thread runs on core 0
static PT_THREAD (protothread_core_0(struct pt *pt))
{
   // Indicate thread beginning
   PT_BEGIN(pt) ;


   // Some variables
   static int i ;
   static uint32_t keypad ;
   static int state = NOT_PRESSED ;
   static int possible_key;


   while(1) {


       gpio_put(LED_PIN, !gpio_get(LED_PIN)) ;


       // Scan the keypad!
       for (i=0; i<KEYROWS; i++) {
           // Set a row low
           gpio_put_masked((0xF << BASE_KEYPAD_PIN),
                           (scancodes[i] << BASE_KEYPAD_PIN)) ;
           // Small delay required
           sleep_us(1) ;
           // Read the keycode
           keypad = ((gpio_get_all() >> BASE_KEYPAD_PIN) & 0x7F) ;
           // Break if button(s) are pressed
           if ((~keypad) & button) break ;
       }
       // If we found a button . . .
       if ((~keypad) & button) {
           // Look for a valid keycode.
           for (i=0; i<NUMKEYS; i++) {
               if (keypad == keycodes[i]) break ;
           }
           // If we don't find one, report invalid keycode
           if (i==NUMKEYS) (i = -1) ;
       }
       // Otherwise, indicate invalid/non-pressed buttons
       else (i=-1) ;


       // MEASURE: print the raw 7-bit scan whenever it changes (wiring check)
       {
           static int last_raw = -1 ;
           int raw = ((~keypad) & button) ? (int)keypad : 0 ;
           if (raw != last_raw) {
               printf("RAW keypad=0x%02x key=%d\n", raw, i) ;
               last_raw = raw ;
           }
       }

       // Debouncing state machine


       switch (state) {
           case NOT_PRESSED:
               if (i >= 0) {
                   possible_key = i ;
                   state = MAYBE_PRESSED ;
               }
               break ;
           case MAYBE_PRESSED:
               if (i == possible_key) {
                   state = PRESSED ;


                   if (possible_key == 0){
                       tone = !tone ;
                       if (tone) {
                           printf("tone on\n") ;
                       } else {
                           printf("tone off\n") ;
                       }


                   } else if (possible_key == 10){
                       // The * key ARMS recording for the next key pressed.
                       // It erases nothing: recordings persist until that key
                       // is deliberately recorded over.
                       record_mode = !record_mode ;
                       recording = false;
                       playing = false;
                       if (record_mode) {
                           printf("record mode on\n") ;
                       } else {
                           printf("record mode off\n") ;
                       }


                   } else if (possible_key == 11){
                       if (!compose_mode){
                           compose_mode = true;
                           compose_length = 0;
                           compose_playing = false;
                           printf("compose mode on\n") ;
                       } else { //playback compose mode
                           compose_mode = false;
                           compose_playing = true;
                           compose_index = 0;
                           printf("compose mode off\n") ;
                       }
                   } else if (possible_key > 0 && possible_key < 10){
                       if (compose_mode) {
                           if (compose_length < MAX_COMPOSE_KEYS) {
                               compose_sequence[compose_length] = possible_key;
                               compose_length++;
                               printf("Added key %d to compose sequence\n", possible_key);
                           }
                       } else {


                           record_key = possible_key;


                           if (record_mode) {
                               // Armed -> capture into this key, clearing only it
                               record_length[record_key] = 0;
                               recording = true;
                               playing = false;
                               tone = true;
                               printf("Recording key %d\n", possible_key);
                               rec_t0 = time_us_64();        // MEASURE


                           } else if (record_length[record_key] > 0) {
                               // Not armed -> play it back. No mode required.
                               recording = false;
                               playing = true;
                               tone = true;
                               printf("Playing key %d\n", possible_key);


                           } else {
                               printf("key %d is empty\n", possible_key);
                           }
                       }
                   } else {
                       state = NOT_PRESSED ;
                   }
               }
               break ;
           case PRESSED:
               if (i != possible_key) {
                   state = MAYBE_NOT_PRESSED ;
               }
               break ;
           case MAYBE_NOT_PRESSED:
               if (i == possible_key) {
                   state = PRESSED ;
                   //tone = false ;
               } else {
                   state = NOT_PRESSED ;
                   // if (recording){
                   //     recording = false;
                   //     printf("recording stopped\n") ;
                   // }


                   if (recording && possible_key == record_key){
                       recording   = false;
                       record_mode = false;   // one recording per * press
                       printf("key %d: %d samples\n",
                              record_key, record_length[record_key]);
                       // MEASURE: how long the key was held, and the samples
                       printf("RECORD key=%d samples=%d held_us=%llu\n", record_key,
                              record_length[record_key], time_us_64() - rec_t0);
                       printf("DUMP key=%d", record_key);
                       for (int k = 0; k < record_length[record_key]; k++)
                           printf(" %d", recordings[record_key][k]);
                       printf("\n");
                   }
               }
               break ;

       }


       PT_YIELD_usec(30000) ;
   }
   // Indicate thread end
   PT_END(pt) ;
}




// MEASURE: status line every 250 ms
static PT_THREAD (protothread_stats(struct pt *pt))
{
   PT_BEGIN(pt);
   static uint32_t n[2], sum[2], mn[2], mx[2], pn, ps, pmn, pmx;
   while (1) {
       PT_YIELD_usec(250000);
       uint32_t irq = save_and_disable_interrupts();
       for (int w = 0; w < 2; w++) {
           n[w] = isr_n[w]; sum[w] = isr_sum[w]; mn[w] = isr_min[w]; mx[w] = isr_max[w];
           isr_n[w] = 0; isr_sum[w] = 0; isr_min[w] = ~0u; isr_max[w] = 0;
       }
       pn = per_n; ps = per_sum; pmn = per_min; pmx = per_max;
       per_n = 0; per_sum = 0; per_min = ~0u; per_max = 0;
       restore_interrupts(irq);
       unsigned int a = adc_read();
       // MEASURE: DAC probe. A jumper from DAC VOUTB to GPIO 27 (ADC1) lets
       // the Pico see its own output: a sine spans a wide min..max
       adc_select_input(1);
       unsigned int pmin = 4095, pmax = 0;
       for (int k = 0; k < 500; k++) {
           unsigned int v = adc_read();
           if (v < pmin) pmin = v;
           if (v > pmax) pmax = v;
       }
       adc_select_input(ADC_MUX);
       printf("PROBE vout_min=%u vout_max=%u\n", pmin, pmax);
       printf("STAT clk=%lu adc=%u incr=%u tone=%d playing=%d rec=%d "
              "on_n=%lu on_sum=%lu on_min=%lu on_max=%lu "
              "off_n=%lu off_sum=%lu off_min=%lu off_max=%lu "
              "per_n=%lu per_sum=%lu per_min=%lu per_max=%lu\n",
              (unsigned long)clock_get_hz(clk_sys), a, phase_incr_main, tone, playing, recording,
              n[1], sum[1], mn[1], mx[1], n[0], sum[0], mn[0], mx[0], pn, ps, pmn, pmx);
   }
   PT_END(pt);
}

int main() {
   // Overclock
   set_sys_clock_khz(150000, true) ;


   // Initialize stdio
   stdio_init_all();
   DEMCR |= (1u << 24) ;          // MEASURE: enable trace, then the cycle counter
   DWT_CYCCNT = 0 ;
   DWT_CTRL |= 1u ;
   // printf("Hello, DAC!\n");


   // Initialize SPI channel (channel, baud rate set to 20MHz)
   spi_init(SPI_PORT, 20000000) ;
   // Format (channel, data bits per transfer, polarity, phase, order)
   spi_set_format(SPI_PORT, 16, 0, 0, 0);


   // Map LED to GPIO port, make it low
   gpio_init(ISR_GPIO) ;
   gpio_set_dir(ISR_GPIO, GPIO_OUT);
   gpio_put(ISR_GPIO, 0) ;


   // Setup the ADC
   adc_init() ;
   adc_gpio_init(ADC_PIN) ;
   adc_gpio_init(27) ;            // MEASURE: DAC probe input
   adc_select_input(ADC_MUX) ;


   // set up LED gpio 25
   gpio_init(LED_PIN) ;
   gpio_set_dir(LED_PIN, GPIO_OUT) ;
   gpio_put(LED_PIN, true);


   ////////////////// KEYPAD INITS ///////////////////////
   // Initialize the keypad GPIO's
   gpio_init_mask((0x7F << BASE_KEYPAD_PIN)) ;
   gpio_set_dir((BASE_KEYPAD_PIN+4), GPIO_IN);
   gpio_set_dir((BASE_KEYPAD_PIN+5), GPIO_IN);
   gpio_set_dir((BASE_KEYPAD_PIN+6), GPIO_IN);
   // Set row-pins to output
   gpio_set_dir_out_masked((0xF << BASE_KEYPAD_PIN)) ;
   // Idle all four row outputs HIGH
   gpio_put_masked((0xF << BASE_KEYPAD_PIN), (0xF << BASE_KEYPAD_PIN)) ;
   // Turn on pull-UP resistors for the column pins, so an unpressed column
   // reads 1 and a closed switch pulls it to 0
   gpio_pull_up((BASE_KEYPAD_PIN+4)) ;
   gpio_pull_up((BASE_KEYPAD_PIN+5)) ;
   gpio_pull_up((BASE_KEYPAD_PIN+6)) ;




   // Map SPI signals to GPIO ports
   gpio_set_function(PIN_MISO, GPIO_FUNC_SPI);
   gpio_set_function(PIN_SCK, GPIO_FUNC_SPI);
   gpio_set_function(PIN_MOSI, GPIO_FUNC_SPI);
   gpio_set_function(PIN_CS, GPIO_FUNC_SPI) ;


   // === build the sine lookup table =======
   // scaled to produce values between 0 and 4096
   int ii;
   for (ii = 0; ii < sine_table_size; ii++){
        sin_table[ii] = (int)(2047*sin((float)ii*6.283/(float)sine_table_size));
   }


   // Enable the interrupt for the alarm (we're using Alarm 0)
   hw_set_bits(&timer_hw->inte, 1u << ALARM_NUM) ;
   // Associate an interrupt handler with the ALARM_IRQ
   irq_set_exclusive_handler(ALARM_IRQ, alarm_irq) ;
   // Enable the alarm interrupt
   irq_set_enabled(ALARM_IRQ, true) ;
   // Write the lower 32 bits of the target time to the alarm register, arming it.
   timer_hw->alarm[ALARM_NUM] = timer_hw->timerawl + DELAY ;


   pt_add_thread(protothread_toggle25);


   pt_add_thread(protothread_playback);


   // Add core 0 threads
   pt_add_thread(protothread_core_0) ;
   pt_add_thread(protothread_stats) ;  // MEASURE


    pt_schedule_start ;


}
