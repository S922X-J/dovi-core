// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Bounds-checked MSB-first bitstream reader and HEVC RBSP emulation-prevention stripper.

#![forbid(unsafe_code)]

use crate::Error;

/// Strips H.265 / HEVC emulation-prevention `0x00 0x00 0x03` bytes from `src` into `dst`.
///
/// Returns the number of decoded RBSP bytes written to `dst`, or `Err(Error::Overflow)`
/// if `dst` is too small.
pub fn strip_emulation(src: &[u8], dst: &mut [u8]) -> Result<usize, Error> {
    let mut out = 0usize;
    let mut zeros = 0u8;

    for &b in src {
        if zeros == 2 && b == 0x03 {
            zeros = 0;
            continue;
        }
        if out >= dst.len() {
            return Err(Error::Overflow);
        }
        dst[out] = b;
        out += 1;
        if b == 0x00 {
            if zeros < 2 {
                zeros += 1;
            }
        } else {
            zeros = 0;
        }
    }
    Ok(out)
}

/// Bounds-checked MSB-first bitstream reader over an immutable byte slice.
#[derive(Clone, Debug)]
pub struct BitReader<'a> {
    data: &'a [u8],
    bit_len: usize,
    bit_pos: usize,
}

impl<'a> BitReader<'a> {
    /// Creates a reader over `data` spanning `bit_len` bits (clamped to `data.len() * 8`).
    pub fn new(data: &'a [u8], bit_len: usize) -> Self {
        let max_bits = data.len().saturating_mul(8);
        Self {
            data,
            bit_len: if bit_len < max_bits { bit_len } else { max_bits },
            bit_pos: 0,
        }
    }

    /// Current bit offset from the start of the buffer.
    #[inline]
    pub fn bit_pos(&self) -> usize {
        self.bit_pos
    }

    /// Total bits available in this reader.
    #[inline]
    pub fn bit_len(&self) -> usize {
        self.bit_len
    }

    /// Remaining unread bits.
    #[inline]
    pub fn bits_left(&self) -> usize {
        self.bit_len.saturating_sub(self.bit_pos)
    }

    /// Returns `true` if any unread bit from `bit_pos..bit_len` is `1`.
    pub fn has_nonzero_remaining(&self) -> bool {
        let mut p = self.bit_pos;
        while p < self.bit_len {
            let byte = self.data[p >> 3];
            let shift = 7 - (p & 7);
            if ((byte >> shift) & 1) != 0 {
                return true;
            }
            p += 1;
        }
        false
    }

    /// Reads `n` bits (`0..=32`) MSB-first.
    pub fn read_u(&mut self, n: u32) -> Result<u32, Error> {
        if n == 0 {
            return Ok(0);
        }
        let n_usize = n as usize;
        if n > 32 || self.bit_pos.checked_add(n_usize).map_or(true, |end| end > self.bit_len) {
            return Err(Error::Truncated);
        }

        let mut val = 0u32;
        for _ in 0..n {
            let byte_idx = self.bit_pos >> 3;
            let bit_idx = 7 - (self.bit_pos & 7);
            val = (val << 1) | (((self.data[byte_idx] >> bit_idx) & 1) as u32);
            self.bit_pos += 1;
        }
        Ok(val)
    }

    /// Reads a single boolean bit.
    #[inline]
    pub fn read_bool(&mut self) -> Result<bool, Error> {
        Ok(self.read_u(1)? != 0)
    }

    /// Reads an unsigned Exp-Golomb coded integer `ue(v)`.
    pub fn read_ue(&mut self) -> Result<u32, Error> {
        let mut leading_zeros = 0u32;
        loop {
            if self.bit_pos >= self.bit_len {
                return Err(Error::Truncated);
            }
            if self.read_u(1)? != 0 {
                break;
            }
            leading_zeros += 1;
            if leading_zeros > 31 {
                return Err(Error::Truncated);
            }
        }

        if leading_zeros == 0 {
            return Ok(0);
        }
        if leading_zeros == 31 {
            let suffix = self.read_u(31)?;
            if suffix > 0 {
                return Err(Error::Truncated);
            }
            return Ok(0x7fff_ffff);
        }

        let suffix = self.read_u(leading_zeros)?;
        Ok(((1u32 << leading_zeros) - 1).wrapping_add(suffix))
    }

    /// Reads a signed Exp-Golomb coded integer `se(v)`.
    pub fn read_se(&mut self) -> Result<i32, Error> {
        let code = self.read_ue()?;
        if code == 0 {
            return Ok(0);
        }
        let mag = ((code + 1) >> 1) as i32;
        if (code & 1) != 0 {
            Ok(mag)
        } else {
            Ok(-mag)
        }
    }

    /// Advances the cursor by `n` bits.
    pub fn skip(&mut self, n: usize) -> Result<(), Error> {
        match self.bit_pos.checked_add(n) {
            Some(end) if end <= self.bit_len => {
                self.bit_pos = end;
                Ok(())
            }
            _ => Err(Error::Truncated),
        }
    }

    /// Advances to the next byte boundary if not already byte-aligned.
    pub fn align_byte(&mut self) -> Result<(), Error> {
        let rem = self.bit_pos & 7;
        if rem != 0 {
            self.skip(8 - rem)?;
        }
        Ok(())
    }
}
