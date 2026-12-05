// ---- Hunter's demo code (unchanged) ----
/**
 * V. Hunter Adams (vha3@cornell.edu)
 * 
 * This demonstration utilizes the MPU6050.
 * It gathers raw accelerometer/gyro measurements, scales
 * them, and plots them to the VGA display. The top plot
 * shows gyro measurements, bottom plot shows accelerometer
 * measurements.
 * 
 * HARDWARE CONNECTIONS
 *  - GPIO 16 ---> VGA Hsync
 *  - GPIO 17 ---> VGA Vsync
 *  - GPIO 18 ---> 470 ohm resistor ---> VGA Green
 *  - GPIO 19 ---> 330 ohm resistor ---> VGA Green
 *  - GPIO 20 ---> 330 ohm resistor ---> VGA Blue
 *  - GPIO 21 ---> 330 ohm resistor ---> VGA Red
 *  - RP2040 GND ---> VGA GND
 *  - GPIO 8 ---> MPU6050 SDA
 *  - GPIO 9 ---> MPU6050 SCL
 *  - 3.3v ---> MPU6050 VCC
 *  - RP2040 GND ---> MPU6050 GND
 */

// ################## BEGIN AI-GENERATED CODE ##################
/*
 * ECE 4760 Lab 3 - 1D helicopter, week 3 demo code (Pico 2)
 * We started from Hunter's demo above, made it our week 2 code, then this.
 * Handout: https://vanhunteradams.com/Pico/Helicopter/Helicopter.html
 *
 * What we changed from the demo:
 *  - instead of plotting raw accel/gyro, we work out the arm angle with a
 *    complementary filter and plot the angle, target and low passed motor
 *    command
 *  - PID in the PWM interrupt sets the motor (Kp 150, Ki 200, Kd 30 at boot)
 *  - serial commands to change the target and gains while it's running
 *  - button: hold it = motor off, let go = 0 deg, +30 at 5 s, -30 at 10 s,
 *    back to 0 at 15 s. press again to restart, no reset needed
 *
 * Extra stuff on top of plain PID (explained in the report):
 *  - feedforward ff_gain*cos(target)^1.8 so the I term doesn't have to
 *    supply all the holding power (type f 0 to turn it off)
 *  - 60 deg/s ramp when it starts from hanging so it doesn't shoot up
 *  - anti-windup so I stops growing when the motor is maxed out
 *  - turned on the IMU's built in low pass filter (in mpu6050.c)
 *
 * Our wiring (the IMU pins moved from the demo):
 *  - GPIO 0  ---> UART TX (to the debug probe)
 *  - GPIO 1  ---> UART RX (from the debug probe)
 *  - GPIO 4  ---> PWM to the motor board, MCU GND to Pico GND
 *  - GPIO 10 ---> MPU6050 3.3V (powered from a pin so we can restart it)
 *  - GPIO 11 ---> button ---> GND (internal pull up, no resistor)
 *  - GPIO 12 ---> MPU6050 SDA
 *  - GPIO 13 ---> MPU6050 SCL
 *  - GPIO 14 ---> toggles every PWM interrupt (scope, should be 500 Hz)
 *  - GPIO 15 ---> toggles every VGA frame
 *  - GPIO 16-21 ---> VGA, same as the demo
 *  - GND ---> VGA, MPU6050, motor board MCU GND, button
 *  Motor board has an IRF520 now (our IRLB8721 died on 23 Oct)
 */
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----



// Include standard libraries
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
// Include PICO libraries
#include "pico/stdlib.h"
#include "pico/multicore.h"
// Include hardware libraries
#include "hardware/pwm.h"
#include "hardware/dma.h"
#include "hardware/irq.h"
#include "hardware/adc.h"
#include "hardware/pio.h"
#include "hardware/i2c.h"
#include "hardware/clocks.h"
#include "hardware/sync.h"
// Include custom libraries
#include "VGA/vga16_graphics_v3.h"
#include "mpu6050.h"
#include "pt_cornell_rp2040_v1_4.h"

// We will start drawing at column 81
#define LEFT_EDGE 81

// ---- BEGIN GROUP-MEMBER CODE (written by a teammate, no AI) ----
// IMU gets its power from this pin so main() can turn it off and on at boot
#define IMU_POWER_PIN 10
// ---- END GROUP-MEMBER CODE ----
// ---- Hunter's demo code (unchanged) ----

// Rescale the measurements for display
#define OLD_RANGE 500.  // (+/- 250)
#define NEW_RANGE 150.  // (looks nice on VGA)
#define OLD_MIN -250. 
#define OLD_MAX 250. 
#define ACCEL_SCALE 120.0

// ################## BEGIN AI-GENERATED CODE ##################
// ---- arm angle (complementary filter) ----
// which IMU axis is which on our arm (we checked on 23 Oct), 0=x 1=y 2=z
#define ARM_AXIS  0      // x goes along the arm
#define UP_AXIS   2      // z points up when the arm is flat
#define GYRO_AXIS 1      // y is the hinge axis
// signs picked so each reading goes up when you lift the arm
#define ARM_SIGN  -1.0f   // x points at the hinge (+1g hanging, -1g straight up)
#define UP_SIGN    1.0f   // z is about +1g when flat
#define GYRO_SIGN  1.0f   // y is positive when the arm goes up (checked by hand)
// our accelerometer is a bit off on x and z (in g). we found these by
// holding the arm hanging, flat and straight up
#define ACCEL_X_OFFSET  0.07f
#define ACCEL_Z_OFFSET -0.22f

#define DT           0.001f    // 1 ms between samples (interrupt is 1 kHz)
#define ACCEL_SMOOTH 0.05f     // accel low pass, smaller = smoother but slower
#define ACCEL_WEIGHT 0.01f     // how much the accel angle counts each sample
#define RAD_TO_DEG   57.29578f // 180 / pi

// smoothed accel readings (g)
float arm_g = 0.0f ;
float up_g = 0.0f ;
// arm angle in degrees, 0 = flat, -90 = hanging straight down
volatile float angle = 0.0f ;
// how fast the arm is turning, deg/s (just the gyro)
volatile float angle_rate = 0.0f ;
// 0 until the first sample sets the starting angle
int angle_started = 0 ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

// Place the plots
#define TOP_PLOT_BOTTOM 230
#define BOTTOM_PLOT_BOTTOM 430
#define PLOT_WIDTH 530
// ################## BEGIN AI-GENERATED CODE ##################
// angle -> screen row (+90 at row 80, 0 at 155, -90 at 230)
#define ANGLE_Y(a) (TOP_PLOT_BOTTOM - 75 - (int)((a) * 75.0f / 90.0f))
// motor command -> screen row (0 at row 430, 6000 at 280)
#define MOTOR_Y(m) (BOTTOM_PLOT_BOTTOM - (int)((m) * 150 / 6000))
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

// Arrays in which raw measurements will be stored
fix15 acceleration[3], gyro[3];

// Arrays for circular display buffer
// ################## BEGIN AI-GENERATED CODE ##################
float angle_hist[PLOT_WIDTH] ;   // arm angle
int motor_hist[PLOT_WIDTH] ;     // low passed motor command
float target_hist[PLOT_WIDTH] ;  // target angle
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

// Pointer to head of buffer
volatile int head = 0 ;

// character array
// ################## BEGIN AI-GENERATED CODE ##################
char screentext[80];
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

// draw speed
// ################## BEGIN AI-GENERATED CODE ##################
// one point every 40 ms -> 530 points is about 21 s, so the 20 s demo fits
volatile int threshold = 40 ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

// Some macros for max/min/abs
#define min(a,b) ((a<b) ? a:b)
#define max(a,b) ((a<b) ? b:a)
#define abs(a) ((a>0) ? a:-a)

// semaphore
static struct pt_sem vga_semaphore ;

// Some paramters for PWM
#define WRAPVAL 6000
#define CLKDIV  25.0
uint slice_num ;

// ################## BEGIN AI-GENERATED CODE ##################
// ---- motor ----
// motor PWM is GPIO 4 (pin 6), slice 2 channel A. 0 = off, 6000 = full
// max command PID is allowed to give. going from 0 to +30 needs ~5700,
// with 5600 it got stuck at +26 (IRF520, 4 Nov). change it with x
#define MOTOR_CAP 5800
volatile int motor_cap = MOTOR_CAP ;
volatile int motor_cmd = 0 ;
// smoothed motor_cmd, only used for the plot
volatile int motor_disp = 0 ;

// ---- PID ----
// 0 = motor set by hand with m, 1 = PID controls it
volatile int pid_on = 0 ;
// where we want the arm (deg)
volatile float target = 0.0f ;
// gains start at our tuned values so the button demo works right away
// (change with p, i, d)
volatile float Kp = 150.0f ;
volatile float Ki = 200.0f ;
volatile float Kd = 30.0f ;
// feedforward = roughly the power it takes to hold the arm flat. we add
// FF_GAIN*cos(aim)^1.8 since that matched how the hold power dropped off
// above/below flat when we measured it. 0 = off (plain PID), change with f
#define FF_GAIN 4700.0f
volatile float ff_gain = FF_GAIN ;
// when PID first turns on, the aim moves toward the target at this many
// deg/s instead of jumping (without it the arm flew ~50 deg past flat).
// after that new targets just jump
#define START_RAMP 60.0f
// where PID is aiming right now (moves toward target during the ramp)
volatile float setpoint = 0.0f ;
// 1 while the startup ramp is going
volatile int starting = 0 ;
// button sequence stuff (see protothread_button)
// 1 while the button is held (after debouncing)
volatile int button_held = 0 ;
// 1 while the sequence runs, and seconds since the button was let go
volatile int seq_running = 0 ;
volatile float seq_time = 0.0f ;
// I term so far, already in motor units
volatile float i_term = 0.0f ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----


void drawAxes() {
    // Draw the static aspects of the display
    setTextSize(1) ;
    setTextColor(WHITE);

    // Draw bottom plot
    drawHLine(75, 430, 5, CYAN) ;
    drawHLine(75, 355, 5, CYAN) ;
    drawHLine(75, 280, 5, CYAN) ;
    drawVLine(80, 280, 150, CYAN) ;
// ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "3000") ;
    setCursor(45, 350) ;
    writeString(screentext) ;
    sprintf(screentext, "6000") ;
    setCursor(45, 280) ;
    writeString(screentext) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    sprintf(screentext, "0") ;
// ################## BEGIN AI-GENERATED CODE ##################
    setCursor(50, 425) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    writeString(screentext) ;
// ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "motor command (low-passed)") ;
    setCursor(85, 265) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    writeString(screentext) ;

    // Draw top plot
    drawHLine(75, 230, 5, CYAN) ;
    drawHLine(75, 155, 5, CYAN) ;
    drawHLine(75, 80, 5, CYAN) ;
    drawVLine(80, 80, 150, CYAN) ;
    sprintf(screentext, "0") ;
    setCursor(50, 150) ;
    writeString(screentext) ;
// ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "+90") ;
    setCursor(50, 75) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    writeString(screentext) ;
// ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "-90") ;
    setCursor(50, 225) ;
    writeString(screentext) ;
    sprintf(screentext, "arm angle (deg)") ;
    setCursor(85, 65) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    writeString(screentext) ;
}

volatile int throttle = 10 ;

// Interrupt service routine
void on_pwm_wrap() {

    // Clear the interrupt flag that brought us here
    pwm_clear_irq(pwm_gpio_to_slice_num(5));
    gpio_put(14, !gpio_get(14)) ;

    // Read the IMU
    // NOTE! This is in 15.16 fixed point. Accel in g's, gyro in deg/s
    // If you want these values in floating point, call fix2float15() on
    // the raw measurements.
    mpu6050_read_raw(acceleration, gyro);

// ################## BEGIN AI-GENERATED CODE ##################
    // ---- arm angle ----
    // accel along the arm and "up" in g, minus our offsets
    float arm_now = ARM_SIGN * (fix2float15(acceleration[ARM_AXIS]) - ACCEL_X_OFFSET) ;
    float up_now  = UP_SIGN  * (fix2float15(acceleration[UP_AXIS])  - ACCEL_Z_OFFSET) ;
    if (!angle_started) {
        arm_g = arm_now ;
        up_g  = up_now ;
    }
    // low pass them because the motor shakes the accel a lot
    arm_g += ACCEL_SMOOTH * (arm_now - arm_g) ;
    up_g  += ACCEL_SMOOTH * (up_now  - up_g) ;
    // angle from gravity only (noisy but doesn't drift)
    float accel_angle = atan2f(arm_g, up_g) * RAD_TO_DEG ;
    // turn rate from the gyro in deg/s (smooth but drifts)
    angle_rate = GYRO_SIGN * fix2float15(gyro[GYRO_AXIS]) ;
    // complementary filter: old angle + gyro turn, pulled a little toward the accel angle
    if (!angle_started) {
        angle = accel_angle ;
        angle_started = 1 ;
    }
    angle = (1.0f - ACCEL_WEIGHT) * (angle + angle_rate * DT) + ACCEL_WEIGHT * accel_angle ;

    // ---- PID ----
    if (pid_on) {
        // startup ramp, otherwise aim straight at the target
        if (starting) {
            float step = START_RAMP * DT ;
            if (setpoint < target - step) setpoint += step ;
            else if (setpoint > target + step) setpoint -= step ;
            else { setpoint = target ; starting = 0 ; }
        }
        else setpoint = target ;
        // error > 0 means the arm is too low
        float error = setpoint - angle ;
        // I term (already times Ki). we skip it during the ramp because that
        // error is just the arm catching up and it made it overshoot
        if (!starting) i_term += Ki * error * DT ;
        if (i_term > WRAPVAL) i_term = WRAPVAL ;   // cap it
        // I can go negative if the feedforward guess is too high
        if (i_term < -ff_gain) i_term = -ff_gain ;
        // P + I + D. D uses the gyro rate directly so we don't have to differentiate
        float out = Kp * error + i_term - Kd * angle_rate ;
        // feedforward from the aim, not the measured angle (so it isn't
        // another feedback loop). skip it if cos < 0
        float c = cosf(setpoint / RAD_TO_DEG) ;
        if (ff_gain > 0.0f && c > 0.0f) out += ff_gain * powf(c, 1.8f) ;
        // anti-windup: if the motor is maxed and the error wants more, undo
        // this sample's I so it doesn't keep building up and overshoot
        if (!starting && ((out > motor_cap && error > 0.0f) || (out < 0 && error < 0.0f)))
            i_term -= Ki * error * DT ;
        // motor can only push up, so clamp to 0..motor_cap
        if (out < 0) out = 0 ;
        if (out > motor_cap) out = motor_cap ;
        motor_cmd = (int)out ;
    }

    // ---- motor ----
    pwm_set_chan_level(slice_num, PWM_CHAN_A, motor_cmd) ;
    // low pass for the screen (the handout's >>4 filter)
    motor_disp = motor_disp + ((motor_cmd - motor_disp) >> 4) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

    // Increment drawspeed controller
    throttle += 1 ;
    // Maintain a circular buffer for display
    if ((throttle >= threshold)) { 
        // Zero drawspeed controller
        throttle = 0 ;

// ################## BEGIN AI-GENERATED CODE ##################
        // Replace oldest data with new sample
        angle_hist[head] = angle ;
        motor_hist[head] = motor_disp ;
        target_hist[head] = target ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

        // Move the pointer to the oldest data
        head = ((head+1) == PLOT_WIDTH) ? 0 : (head + 1) ;

    }
}

static PT_THREAD (protothread_draw(struct pt *pt))
{
    PT_BEGIN(pt) ;

    static int start ;
    static int i ;

    // Draw axes
    drawAxes() ;
    // Copy to other buffer
    copy_buffer_to_other() ;

    while(1) {
        // Wait for a buffer swap
        PT_YIELD_UNTIL(pt, draw_start_signal()) ;
        gpio_put(15, !gpio_get(15)) ;
        
        // Clear the buffer, draw the axes
        clearLowFrame(0, BLACK) ;
        drawAxes() ;

// ################## BEGIN AI-GENERATED CODE ##################
        // angle in big text top left
        setTextSize(2) ;
        setCursor(10, 10) ;
        sprintf(screentext, "angle %6.1f deg", angle) ;
        writeString(screentext) ;
        // target, gains, feedforward and motor command
        setTextSize(1) ;
        setCursor(10, 34) ;
        sprintf(screentext, "%s  target %.1f  Kp %.2f  Ki %.2f  Kd %.2f  ff %.0f  motor %d",
                pid_on ? "PID" : "manual", target, Kp, Ki, Kd, ff_gain, motor_cmd) ;
        writeString(screentext) ;
        // button / sequence status
        setCursor(10, 46) ;
        if (button_held) sprintf(screentext, "button held: motor off") ;
        else if (seq_running) sprintf(screentext, "sequence %4.1f s", seq_time) ;
        else sprintf(screentext, "                ") ;
        writeString(screentext) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----

        // Plot data oldest-->newest
        start = head ;
        for (i = 0; i < PLOT_WIDTH; i++) {
// ################## BEGIN AI-GENERATED CODE ##################
            // target in yellow (drawn first so the angle is on top)
            drawPixel(LEFT_EDGE + i, ANGLE_Y(target_hist[start]), YELLOW) ;
            // top plot: arm angle (white)
            drawPixel(LEFT_EDGE + i, ANGLE_Y(angle_hist[start]), WHITE) ;
            // bottom plot: low passed motor command (green)
            drawPixel(LEFT_EDGE + i, MOTOR_Y(motor_hist[start]), GREEN) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
            start = ((start+1)==PLOT_WIDTH) ? 0 : (start+1) ;
        }
    }

// ################## BEGIN AI-GENERATED CODE ##################
    PT_END(pt) ;
}

// ---- button demo sequence ----
#define BUTTON_PIN 11      // GPIO 11 (pin 15), goes to GND when pressed

// turn PID on with a new target. if it was off, reset I and start the
// ramp from wherever the arm is now
void pid_go(float new_target) {
    target = new_target ;
    if (!pid_on) {
        i_term = 0.0f ;
        setpoint = angle ;
        starting = 1 ;
    }
    pid_on = 1 ;
}

// PID off and motor off
void pid_stop() {
    pid_on = 0 ;
    motor_cmd = 0 ;
}

// button thread, checks every 10 ms. it has to read the same 3 times in a
// row (30 ms) before we count it, to debounce
static PT_THREAD (protothread_button(struct pt *pt))
{
    PT_BEGIN(pt) ;
    static int same = 0 ;
    static int last_raw = 0 ;
    static uint32_t seq_start = 0 ;
    while(1) {
        PT_YIELD_usec(10000) ;
        // pressed = pin pulled to GND = 0
        int raw = !gpio_get(BUTTON_PIN) ;
        if (raw == last_raw) same++ ;
        else same = 0 ;
        last_raw = raw ;
        if (same == 3) {
            if (raw && !button_held) {
                // pressed: motor off, stop the sequence
                button_held = 1 ;
                seq_running = 0 ;
                pid_stop() ;
            }
            else if (!raw && button_held) {
                // let go: start the sequence at 0 deg
                button_held = 0 ;
                seq_start = time_us_32() ;
                seq_running = 1 ;
                pid_go(0.0f) ;
            }
        }
        // keep the motor off the whole time it's held
        if (button_held) pid_stop() ;
        // 0, then +30 at 5 s, -30 at 10 s, 0 at 15 s
        if (seq_running) {
            seq_time = (time_us_32() - seq_start) / 1000000.0f ;
            if (seq_time >= 15.0f) { target = 0.0f ; seq_running = 0 ; }
            else if (seq_time >= 10.0f) target = -30.0f ;
            else if (seq_time >= 5.0f) target = 30.0f ;
            else target = 0.0f ;
        }
    }
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    PT_END(pt) ;
}

// User input thread. User can change draw speed
static PT_THREAD (protothread_serial(struct pt *pt))
{
    PT_BEGIN(pt) ;
    static char classifier ;
    static int test_in ;
    static float float_in ;
    while(1) {
// ---- BEGIN GROUP-MEMBER CODE (written by a teammate, no AI) ----
        sprintf(pt_serial_out_buffer, "input a command:\r\n");
// ---- END GROUP-MEMBER CODE ----
// ---- Hunter's demo code (unchanged) ----
        serial_write ;
        // spawn a thread to do the non-blocking serial read
        serial_read ;
        // convert input string to number
        sscanf(pt_serial_in_buffer,"%c", &classifier) ;

        // num_independents = test_in ;
        if (classifier=='t') {
// ---- BEGIN GROUP-MEMBER CODE (written by a teammate, no AI) ----
            sprintf(pt_serial_out_buffer, "timestep:\r\n");
// ---- END GROUP-MEMBER CODE ----
// ---- Hunter's demo code (unchanged) ----
            serial_write ;
            serial_read ;
            // convert input string to number
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in > 0) {
                threshold = test_in ;
            }
// ################## BEGIN AI-GENERATED CODE ##################
        }
        // m: set the motor directly (no PID), 0-6000
        else if (classifier=='m') {
            sprintf(pt_serial_out_buffer, "motor (0-6000):\r\n");
            serial_write ;
            serial_read ;
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in >= 0 && test_in <= WRAPVAL) {
                pid_on = 0 ;
                motor_cmd = test_in ;
            }
        }
        // a: set the target angle and turn PID on
        else if (classifier=='a') {
            sprintf(pt_serial_out_buffer, "target angle (deg):\r\n");
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1) {
                seq_running = 0 ;           // stops the button sequence
                pid_go(float_in) ;
            }
        }
        // p, i, d: change a gain (used on the next sample)
        else if (classifier=='p' || classifier=='i' || classifier=='d') {
            sprintf(pt_serial_out_buffer, "K%c:\r\n", classifier);
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1) {
                if (classifier=='p') Kp = float_in ;
                if (classifier=='i') Ki = float_in ;
                if (classifier=='d') Kd = float_in ;
            }
        }
        // x: change the motor cap
        else if (classifier=='x') {
            sprintf(pt_serial_out_buffer, "motor cap (0-6000):\r\n");
            serial_write ;
            serial_read ;
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in >= 0 && test_in <= WRAPVAL) motor_cap = test_in ;
        }
        // f: feedforward gain, 0 = plain PID
        else if (classifier=='f') {
            sprintf(pt_serial_out_buffer, "feedforward (0 = off):\r\n");
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1 && float_in >= 0.0f)
                ff_gain = float_in ;
        }
        // s: stop everything
        else if (classifier=='s') {
            seq_running = 0 ;
            pid_stop() ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
        }
    }
    PT_END(pt) ;
}

// Entry point for core 1
void core1_entry() {
    gpio_init(15) ;
    gpio_set_dir(15, GPIO_OUT) ;
    gpio_put(15, 0) ;
    pt_add_thread(protothread_draw) ;
    pt_schedule_start ;
}

int main() {

    // Overclock
    set_sys_clock_khz(150000, true) ;

    // Initialize stdio
    stdio_init_all();

    // Initialize VGA
    initVGA() ;

    ////////////////////////////////////////////////////////////////////////
    ///////////////////////// I2C CONFIGURATION ////////////////////////////
// ---- BEGIN GROUP-MEMBER CODE (written by a teammate, no AI) ----
    // Power-cycle the IMU so it always starts fresh, even if the Pico
    // reset in the middle of a read
    gpio_init(IMU_POWER_PIN) ;
    gpio_set_dir(IMU_POWER_PIN, GPIO_OUT) ;
    gpio_set_drive_strength(IMU_POWER_PIN, GPIO_DRIVE_STRENGTH_12MA) ;
    // Hold SDA and SCL low while it's off, or it can stay half-powered through them
    gpio_init(SDA_PIN) ; gpio_set_dir(SDA_PIN, GPIO_OUT) ; gpio_put(SDA_PIN, 0) ;
    gpio_init(SCL_PIN) ; gpio_set_dir(SCL_PIN, GPIO_OUT) ; gpio_put(SCL_PIN, 0) ;
    gpio_put(IMU_POWER_PIN, 0) ;   // IMU off
    sleep_ms(500) ;
    gpio_put(IMU_POWER_PIN, 1) ;   // IMU on
    sleep_ms(100) ;                // give it time to start up
// ---- END GROUP-MEMBER CODE ----

// ################## BEGIN AI-GENERATED CODE ##################
    // if the Pico reset in the middle of an IMU read, the IMU can get stuck
    // holding SDA low and I2C hangs. clocking SCL 9 times frees it
    gpio_init(SDA_PIN) ;
    gpio_set_dir(SDA_PIN, GPIO_IN) ;
    gpio_pull_up(SDA_PIN) ;
    gpio_init(SCL_PIN) ;
    gpio_set_dir(SCL_PIN, GPIO_OUT) ;
    for (int i = 0; i < 9; i++) {
        gpio_put(SCL_PIN, 0) ; sleep_us(5) ;
        gpio_put(SCL_PIN, 1) ; sleep_us(5) ;
    }
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    i2c_init(I2C_CHAN, I2C_BAUD_RATE) ;
    gpio_set_function(SDA_PIN, GPIO_FUNC_I2C) ;
    gpio_set_function(SCL_PIN, GPIO_FUNC_I2C) ;

    // MPU6050 initialization
    mpu6050_reset();
    mpu6050_read_raw(acceleration, gyro);

    ////////////////////////////////////////////////////////////////////////
    ///////////////////////// PWM CONFIGURATION ////////////////////////////
    ////////////////////////////////////////////////////////////////////////
    // Tell GPIO's 4,5 that they allocated to the PWM
    gpio_set_function(5, GPIO_FUNC_PWM);
    gpio_set_function(4, GPIO_FUNC_PWM);

    // Find out which PWM slice is connected to GPIO 5 (it's slice 2, same for 4)
    slice_num = pwm_gpio_to_slice_num(5);

    // Mask our slice's IRQ output into the PWM block's single interrupt line,
    // and register our interrupt handler
    pwm_clear_irq(slice_num);
    pwm_set_irq_enabled(slice_num, true);
    irq_set_exclusive_handler(PWM_IRQ_WRAP, on_pwm_wrap);
    irq_set_enabled(PWM_IRQ_WRAP, true);

    // This section configures the period of the PWM signals
    pwm_set_wrap(slice_num, WRAPVAL) ;
    pwm_set_clkdiv(slice_num, CLKDIV) ;

    // This sets duty cycle
    pwm_set_chan_level(slice_num, PWM_CHAN_B, 0);
    pwm_set_chan_level(slice_num, PWM_CHAN_A, 0);

    // Start the channel
    pwm_set_mask_enabled((1u << slice_num));

   
    ////////////////////////////////////////////////////////////////////////
    ///////////////////////////// ROCK AND ROLL ////////////////////////////
    ////////////////////////////////////////////////////////////////////////
    // start core 1 
    multicore_reset_core1();
    multicore_launch_core1(core1_entry);

    // start core 0
    gpio_init(14) ;
    gpio_set_dir(14, GPIO_OUT) ;
    gpio_put(14, 0) ;
// ################## BEGIN AI-GENERATED CODE ##################
    // button pin, input with pull up
    gpio_init(BUTTON_PIN) ;
    gpio_set_dir(BUTTON_PIN, GPIO_IN) ;
    gpio_pull_up(BUTTON_PIN) ;
    pt_add_thread(protothread_button) ;
// ################### END AI-GENERATED CODE ###################
// ---- Hunter's demo code (unchanged) ----
    pt_add_thread(protothread_serial) ;
    pt_schedule_start ;

}
