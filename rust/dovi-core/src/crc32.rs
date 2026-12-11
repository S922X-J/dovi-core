// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Standard MPEG-2 CRC-32 (polynomial `0x04c11db7`, MSB-first, init `!seed`, no final XOR).

#![forbid(unsafe_code)]

/// Computes MPEG-2 CRC-32 over `data` starting from `seed` (initial register `!seed`).
#[inline]
pub fn crc32_mpeg2(data: &[u8], seed: u32) -> u32 {
    let mut crc = !seed;
    for &byte in data {
        crc ^= (byte as u32) << 24;
        for _ in 0..8 {
            if (crc & 0x8000_0000) != 0 {
                crc = (crc << 1) ^ 0x04c1_1db7;
            } else {
                crc <<= 1;
            }
        }
    }
    crc
}
