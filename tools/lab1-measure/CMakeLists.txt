# == DO NOT EDIT THE FOLLOWING LINES for the Raspberry Pi Pico VS Code Extension to work ==
if(WIN32)
    set(USERHOME $ENV{USERPROFILE})
else()
    set(USERHOME $ENV{HOME})
endif()
set(sdkVersion 2.3.0)
set(toolchainVersion 15_2_Rel1)
set(picotoolVersion 2.3.0)
set(picoVscode ${USERHOME}/.pico-sdk/cmake/pico-vscode.cmake)
if (EXISTS ${picoVscode})
    include(${picoVscode})
endif()
# ====================================================================================
set(PICO_BOARD pico2 CACHE STRING "Board type")

# cmake version
cmake_minimum_required(VERSION 3.13)

# include the sdk.cmake file
include(pico_sdk_import.cmake)

# give the project a name (anything you want)
project(lab1_measure C CXX ASM)

# initialize the sdk
pico_sdk_init()

add_executable(lab1_measure measure.c)

target_sources(lab1_measure PRIVATE measure.c)

target_link_libraries(lab1_measure 
    pico_stdlib 
    pico_bootsel_via_double_reset 
    hardware_spi 
    hardware_timer 
    hardware_irq pico_bootsel_via_double_reset 
    pico_sync
    hardware_sync
    hardware_vreg
    hardware_clocks
    hardware_adc
    pico_multicore
    hardware_pio
    hardware_dma
)

pico_add_extra_outputs(lab1_measure)
pico_enable_stdio_usb(lab1_measure 1)
pico_enable_stdio_uart(lab1_measure 0)