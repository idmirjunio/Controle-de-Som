// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>

#define SOM31_MAX_CHANNELS 32
#define SOM31_MULTI_VERSION 1
#define TONE_SLOTS 6
typedef struct { float gain,mode; double peak[5],detect[5]; } Tone;

typedef struct {
    double gain, delay, b[11][5];
    Tone tones[TONE_SLOTS];
    uint32_t lfe, reserved;
} MultiChannel;

// Only seq, tick and clips are shared counters. The controller publishes
// the configuration between odd/even seq values, DSP owns the meters.
typedef struct {
    uint32_t seq, rate, tick, clips, version, count;
    float output[SOM31_MAX_CHANNELS];
    uint32_t reserved, testing;
    MultiChannel channels[SOM31_MAX_CHANNELS];
} MultiPanel;
