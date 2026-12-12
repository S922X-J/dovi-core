// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room `#![no_std]` integer-only HDR10+ (SMPTE ST 2094-40) to Dolby Vision
//! Profile 8.1 (CMv2.9, 2-L2) dynamic metadata converter.
//!
//! Bit-exact with `src/dovi_hdr10plus.c` and kernel `meson_dovi_hdr10plus.c`:
//! - Zero floating-point arithmetic, zero heap allocation, and zero runtime matrix
//!   inversion (`#![forbid(unsafe_code)]`).
//! - Parses both full-precision ITU-T T.35 ST 2094-40 payloads (HEVC SEI type 4 /
//!   AV1 OBU) and 27-byte CTA-861 HDR10+ HDMI VSIF blobs (`OUI 0x90848b`), and packs
//!   27-byte VSIF payloads for native HDR10+ sinks.
//! - Computes L1 (`min_pq`, `max_pq`, `avg_pq`) via PQ12 trapezoidal quadrature
//!   with stateful shot-boundary hysteresis (`scene_refresh_flag`) and intra-shot
//!   3/4-prev + 1/4-curr EMA smoothing.
//! - Evaluates ST 2094-40 §6.2.4 relative Bézier curves via Q16 integer De Casteljau
//!   and fits Dolby Vision L2 creative trims `(trim_offset, trim_slope, trim_power)`
//!   via three 15-tap integer dot products against the compile-time 3x15 Moore-Penrose
//!   pseudoinverse of basis `{1, u - 1/2, u(1 - u)}` at `u_k = k/16` (`k = 1..15`).
//! - Packs a CMv2.9 Profile 8.1 RPU (`0x19 .. payload .. CRC32 .. 0x80`) with
//!   H.265 `0x00 0x00 0x03` emulation-prevention bytes and no unsolicited `L254`.

#![forbid(unsafe_code)]

use crate::bitstream::{strip_emulation, BitReader};
use crate::crc32::crc32_mpeg2;
use crate::tm_lut::l_to_pq12;
use crate::Error;

/// Maximum distribution percentiles in ST 2094-40 (`u(4)`).
pub const MAX_DIST_PERCENTILES: usize = 15;
/// Maximum Bézier curve anchors in ST 2094-40 (`u(4)`).
pub const MAX_BEZIER_ANCHORS: usize = 15;
/// Maximum output buffer needed for a packed Profile 8.1 CMv2.9 RPU with EPB.
pub const MAX_P81_RPU_BYTES: usize = 384;
/// Length of a CTA-861 App Ver 1 HDR10+ HDMI VSIF payload (`PB1..PB27`).
pub const VSIF27_LEN: usize = 27;

/// IEEE OUI `0x90848b` (HDR10+ Technologies, LLC) in little-endian HDMI VSIF order.
pub const HDR10PLUS_OUI: [u8; 3] = [0x8b, 0x84, 0x90];
/// 6-byte ITU-T T.35 ST 2094-40 header (`country=0xB5, provider=0x003C, oriented=0x0001, app_id=0x04`).
pub const T35_HEADER: [u8; 6] = [0xb5, 0x00, 0x3c, 0x00, 0x01, 0x04];

/// Dolby CM floor for L1 `max_pq` (`100 cd/m^2` in 12-bit ST 2084 PQ).
pub const PQ12_100_NITS: u16 = 2081;
/// Reference 400-nit fallback target display PQ12 code.
pub const PQ12_400_NITS_FALLBACK: u16 = 2667;
/// Second L2 anchor target (`1000 cd/m^2` in 12-bit ST 2084 PQ).
pub const PQ12_1000_NITS: u16 = 3079;
/// Neutral 12-bit Dolby Vision L2 trim value (`0.0` offset / `1.0` gain).
pub const L2_TRIM_NEUTRAL: u16 = 2048;

/// Standard 9 percentile indices carried in a 27-byte HDR10+ HDMI VSIF (`PB6..PB14`).
const VSIF27_PERCENTAGES: [u8; 9] = [1, 5, 10, 25, 50, 75, 90, 95, 99];

/// BT.2020 NCLS limited-range `ycc_to_rgb_coef` (Q13) for Profile 8.1 DM metadata.
const P81_BT2020_YCC_TO_RGB_Q13: [i16; 9] = [
    9574, 0, 13802, 9574, -1540, -5348, 9574, 17610, 0,
];
/// BT.2020 limited-range `ycc_to_rgb_offset` for Profile 8.1 DM metadata.
const P81_BT2020_YCC_TO_RGB_OFF: [u32; 3] = [1 << 24, 1 << 27, 1 << 27];
/// BT.2020 RGB-to-LMS matrix (Q14) for Profile 8.1 DM metadata.
const P81_BT2020_RGB_TO_LMS_Q14: [i16; 9] = [
    7222, 8771, 390, 2654, 12430, 1300, 0, 422, 15962,
];

/// Compile-time Q16 Moore-Penrose pseudoinverse `(A^T A)^-1 A^T` row 0 (offset basis `1`)
/// sampled at `u_k = k/16` (`k = 1..15`).
pub const P_OFFSET_Q16: [i32; 15] = [
    26214, 16852, 8930, 2449, -2593, -6194, -8354, -9074, -8354, -6194, -2593, 2449, 8930, 16852,
    26214,
];
/// Compile-time Q16 Moore-Penrose pseudoinverse `(A^T A)^-1 A^T` row 1 (slope basis `u - 1/2`).
pub const P_SLOPE_Q16: [i32; 15] = [
    -26214, -22469, -18725, -14980, -11235, -7490, -3745, 0, 3745, 7490, 11235, 14980, 18725,
    22469, 26214,
];
/// Compile-time Q16 Moore-Penrose pseudoinverse `(A^T A)^-1 A^T` row 2 (power basis `u(1 - u)`).
pub const P_POWER_Q16: [i32; 15] = [
    -123362, -70493, -25757, 10845, 39313, 59648, 71848, 75915, 71848, 59648, 39313, 10845, -25757,
    -70493, -123362,
];

/// Parsed Window-0 ST 2094-40 metadata, layout-identical to `struct dovi_hdr10plus_md`
/// in `include/dovi_hdr10plus.h`.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Hdr10PlusMd {
    /// Targeted system display maximum luminance in `0.0001 cd/m^2` units.
    pub target_display_max_lum_0001: u32,
    /// Maximum scene color light level `(R, G, B)` in `0.1 cd/m^2` units.
    pub maxscl_01: [u32; 3],
    /// Average maxRGB in `0.1 cd/m^2` units.
    pub avg_maxrgb_01: u32,
    pub num_dist: u8,
    pub dist_pct: [u8; MAX_DIST_PERCENTILES],
    /// Quantile luminance values in `0.1 cd/m^2` units.
    pub dist_val_01: [u32; MAX_DIST_PERCENTILES],
    pub tone_mapping_flag: bool,
    /// Normalized knee point X in `[0..4095]`.
    pub knee_x_12: u16,
    /// Normalized knee point Y in `[0..4095]`.
    pub knee_y_12: u16,
    pub num_anchors: u8,
    /// Normalized intermediate Bézier curve anchors in `[0..1023]` relative to `[KP_y, 1.0]`.
    pub anchors_10: [u16; MAX_BEZIER_ANCHORS],
    pub color_sat_flag: bool,
    /// Color saturation weight (`scale 1/8`, `8 = 1.0`).
    pub color_sat_weight: u8,

    /// Optional static HDR10 mastering/CLL metadata (SEI 137 / SEI 144).
    pub has_mdcv: bool,
    pub has_cll: bool,
    pub source_min_pq: u16,
    pub source_max_pq: u16,
    pub max_cll: u16,
    pub max_fall: u16,
    pub min_lum_10000: u16,
    pub max_lum: u16,
}

/// Stateful shot-hysteresis and intra-shot EMA smoothing context, layout-identical to
/// `struct dovi_hdr10plus_ctx` in `include/dovi_hdr10plus.h`.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Hdr10PlusCtx {
    pub valid: bool,
    pub prev_min_pq: u16,
    pub prev_max_pq: u16,
    pub prev_avg_pq: u16,
    pub ema_avg_pq: u16,
    pub ema_max_pq: u16,
    pub prev_num_anchors: u8,
    pub prev_anchors_10: [u16; MAX_BEZIER_ANCHORS],
}

impl Hdr10PlusCtx {
    /// Creates a fresh zeroed converter context.
    pub const fn new() -> Self {
        Self {
            valid: false,
            prev_min_pq: 0,
            prev_max_pq: 0,
            prev_avg_pq: 0,
            ema_avg_pq: 0,
            ema_max_pq: 0,
            prev_num_anchors: 0,
            prev_anchors_10: [0; MAX_BEZIER_ANCHORS],
        }
    }

    /// Resets temporal shot-hysteresis state (matching `dovi_hdr10plus_ctx_init`).
    pub fn reset(&mut self) {
        *self = Self::new();
    }
}

/// Dolby Vision CMv2.9 Level-1 luminance summary (12-bit PQ codes `[0..4095]`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct L1Summary {
    pub min_pq: u16,
    pub max_pq: u16,
    pub avg_pq: u16,
}

/// Dolby Vision CMv2.9 Level-2 creative trim block (all fields 12-bit `[0..4095]`).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct L2Trim {
    pub target_max_pq: u16,
    pub trim_slope: u16,
    pub trim_offset: u16,
    pub trim_power: u16,
    pub trim_chroma_weight: u16,
    pub trim_saturation_gain: u16,
    pub ms_weight: u16,
}

impl L2Trim {
    /// Neutral (identity) L2 trim for a given `target_max_pq`.
    pub const fn neutral(target_max_pq: u16) -> Self {
        Self {
            target_max_pq,
            trim_slope: L2_TRIM_NEUTRAL,
            trim_offset: L2_TRIM_NEUTRAL,
            trim_power: L2_TRIM_NEUTRAL,
            trim_chroma_weight: L2_TRIM_NEUTRAL,
            trim_saturation_gain: L2_TRIM_NEUTRAL,
            ms_weight: L2_TRIM_NEUTRAL,
        }
    }
}

impl Default for L2Trim {
    fn default() -> Self {
        Self::neutral(PQ12_1000_NITS)
    }
}

/// Converts luminance in `0.1 cd/m^2` units (`0..=100_000`) to 12-bit ST 2084 PQ `[0..4095]`.
#[inline]
pub fn pq12_from_01_nits(nits_01: u32) -> u16 {
    if nits_01 == 0 {
        return 0;
    }
    if nits_01 >= 100_000 {
        return 4095;
    }
    let q18 = ((nits_01 as u64) * 262_144 + 5) / 10;
    l_to_pq12(q18 as u32)
}

/// Converts luminance in `0.0001 cd/m^2` units (`0..=100_000_000`) to 12-bit ST 2084 PQ `[0..4095]`.
#[inline]
pub fn pq12_from_0001_nits(nits_0001: u32) -> u16 {
    if nits_0001 == 0 {
        return 0;
    }
    if nits_0001 >= 100_000_000 {
        return 4095;
    }
    let q18 = ((nits_0001 as u64) * 262_144 + 5_000) / 10_000;
    l_to_pq12(q18 as u32)
}

/// Inserts H.265 / HEVC emulation-prevention `0x03` bytes after any `0x00 0x00`
/// sequence preceding `0x00..=0x03`.
pub fn insert_emulation(src: &[u8], dst: &mut [u8]) -> Result<usize, Error> {
    let mut out = 0usize;
    let mut zeros = 0u8;

    for &b in src {
        if zeros == 2 && b <= 0x03 {
            if out >= dst.len() {
                return Err(Error::Overflow);
            }
            dst[out] = 0x03;
            out += 1;
            zeros = 0;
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

/// Bounds-checked MSB-first bitstream writer over a mutable byte slice.
struct BitWriter<'a> {
    buf: &'a mut [u8],
    bit_pos: usize,
}

impl<'a> BitWriter<'a> {
    fn new(buf: &'a mut [u8]) -> Self {
        for b in buf.iter_mut() {
            *b = 0;
        }
        Self { buf, bit_pos: 0 }
    }

    fn write_u(&mut self, n: u32, val: u32) -> Result<(), Error> {
        if n == 0 {
            return Ok(());
        }
        if n > 32 {
            return Err(Error::InvalidArgs);
        }
        let max_bits = self.buf.len().saturating_mul(8);
        if self
            .bit_pos
            .checked_add(n as usize)
            .map_or(true, |end| end > max_bits)
        {
            return Err(Error::Overflow);
        }

        for i in (0..n).rev() {
            let bit = ((val >> i) & 1) as u8;
            if bit != 0 {
                let byte_idx = self.bit_pos >> 3;
                let shift = 7 - (self.bit_pos & 7);
                self.buf[byte_idx] |= 1u8 << shift;
            }
            self.bit_pos += 1;
        }
        Ok(())
    }

    #[inline]
    fn write_bool(&mut self, v: bool) -> Result<(), Error> {
        self.write_u(1, u32::from(v))
    }

    fn write_ue(&mut self, val: u32) -> Result<(), Error> {
        let code = (val as u64) + 1;
        let bits = 64 - code.leading_zeros();
        let leading_zeros = bits - 1;
        if leading_zeros > 0 {
            self.write_u(leading_zeros, 0)?;
        }
        if bits <= 32 {
            self.write_u(bits, code as u32)
        } else {
            self.write_u(1, (code >> 32) as u32)?;
            self.write_u(32, code as u32)
        }
    }

    fn write_se(&mut self, val: i32) -> Result<(), Error> {
        let code = if val <= 0 {
            (val.unsigned_abs()).saturating_mul(2)
        } else {
            (val as u32).saturating_mul(2) - 1
        };
        self.write_ue(code)
    }

    fn align_byte_zero(&mut self) -> Result<(), Error> {
        let rem = self.bit_pos & 7;
        if rem != 0 {
            self.write_u((8 - rem) as u32, 0)?;
        }
        Ok(())
    }

    fn byte_len(&self) -> usize {
        self.bit_pos >> 3
    }
}

/// Parses a clean (RBSP) ITU-T T.35 SMPTE ST 2094-40 payload starting with
/// `B5 00 3C 00 01 04`, bit-exact with `dovi_hdr10plus_parse_t35`.
pub fn parse_t35(payload: &[u8]) -> Result<Hdr10PlusMd, Error> {
    if payload.len() < 16 {
        return Err(Error::InvalidArgs);
    }

    let mut bs = BitReader::new(payload, payload.len() * 8);
    let country = bs.read_u(8)?;
    let provider = bs.read_u(16)?;
    let oriented = bs.read_u(16)?;
    let app_id = bs.read_u(8)?;
    let app_ver = bs.read_u(8)?;
    if country != 0xb5 || provider != 0x003c || oriented != 0x0001 || app_id != 0x04 || app_ver > 1
    {
        return Err(Error::Framing);
    }

    let num_win = bs.read_u(2)?;
    if !(1..=3).contains(&num_win) {
        return Err(Error::OutOfRange);
    }

    // Skip optional extra window geometry headers (ST 2094-40 Table 1: 153 bits each)
    for _ in 1..num_win {
        bs.skip(153)?;
    }

    let mut out = Hdr10PlusMd::default();
    let mut target_lum = bs.read_u(27)?;
    // Normalize encoders emitting 1 cd/m^2 units (e.g. 400/1000) to 0.0001 cd/m^2
    if target_lum > 0 && target_lum <= 10_000 {
        target_lum *= 10_000;
    }
    out.target_display_max_lum_0001 = target_lum;

    if bs.read_bool()? {
        let rows = bs.read_u(5)? as usize;
        let cols = bs.read_u(5)? as usize;
        bs.skip(rows * cols * 4)?;
    }

    // Luminance distributions per window (retain Window 0)
    for w in 0..num_win {
        let maxscl = [bs.read_u(17)?, bs.read_u(17)?, bs.read_u(17)?];
        let avg = bs.read_u(17)?;
        let ndist = bs.read_u(4)? as usize;

        if w == 0 {
            out.maxscl_01 = maxscl;
            out.avg_maxrgb_01 = avg;
            out.num_dist = ndist.min(MAX_DIST_PERCENTILES) as u8;
        }
        for i in 0..ndist {
            let pct = bs.read_u(7)? as u8;
            let val = bs.read_u(17)?;
            if w == 0 && i < MAX_DIST_PERCENTILES {
                out.dist_pct[i] = pct;
                out.dist_val_01[i] = val;
            }
        }
        bs.skip(10)?; // fraction_bright_pixels
    }

    if bs.read_bool()? {
        let rows = bs.read_u(5)? as usize;
        let cols = bs.read_u(5)? as usize;
        bs.skip(rows * cols * 4)?;
    }

    // Tone-mapping Bézier curves per window (retain Window 0)
    for w in 0..num_win {
        let tm_flag = bs.read_bool()?;
        if tm_flag {
            let kx = bs.read_u(12)? as u16;
            let ky = bs.read_u(12)? as u16;
            let nanc = bs.read_u(4)? as usize;

            if w == 0 {
                out.tone_mapping_flag = true;
                out.knee_x_12 = kx;
                out.knee_y_12 = ky;
                out.num_anchors = nanc.min(MAX_BEZIER_ANCHORS) as u8;
            }
            for i in 0..nanc {
                let a = bs.read_u(10)? as u16;
                if w == 0 && i < MAX_BEZIER_ANCHORS {
                    out.anchors_10[i] = a;
                }
            }
        }
        if bs.read_bool()? {
            let wgt = bs.read_u(6)? as u8;
            if w == 0 {
                out.color_sat_flag = true;
                out.color_sat_weight = wgt;
            }
        }
    }

    Ok(out)
}

/// Strips H.265 `0x00 0x00 0x03` emulation-prevention bytes from an EBSP T.35
/// payload and parses ST 2094-40 metadata.
pub fn parse_t35_epb(ebsp: &[u8]) -> Result<Hdr10PlusMd, Error> {
    let mut rbsp = [0u8; 512];
    let n = strip_emulation(ebsp, &mut rbsp)?;
    parse_t35(&rbsp[..n])
}

/// Parses a 27-byte CTA-861 App Ver 1 HDR10+ HDMI VSIF payload (`PB1..PB27`,
/// starting with OUI `0x8B, 0x84, 0x90`), bit-exact with `dovi_hdr10plus_parse_vsif27`.
pub fn parse_vsif27(vsif: &[u8]) -> Result<Hdr10PlusMd, Error> {
    if vsif.len() < VSIF27_LEN {
        return Err(Error::Truncated);
    }
    if vsif[..3] != HDR10PLUS_OUI {
        return Err(Error::Framing);
    }

    let app_ver = (vsif[3] >> 6) & 0x03;
    if app_ver != 1 {
        return Err(Error::OutOfRange);
    }

    let mut out = Hdr10PlusMd::default();
    let tgt_nits = (((vsif[3] >> 1) & 0x1f) as u32) * 32;
    out.target_display_max_lum_0001 = tgt_nits * 10_000;
    out.avg_maxrgb_01 = (vsif[4] as u32) * 160;

    out.num_dist = 9;
    let mut max_val = 0u32;
    for i in 0..9 {
        let v01 = (vsif[5 + i] as u32) * 160;
        out.dist_pct[i] = VSIF27_PERCENTAGES[i];
        out.dist_val_01[i] = v01;
        if v01 > max_val {
            max_val = v01;
        }
    }
    out.maxscl_01 = [max_val; 3];

    let nanc = (((vsif[14] >> 4) & 0x0f) as usize).min(9);
    let kx = ((((vsif[14] & 0x0f) as u32) << 6) | ((vsif[15] >> 2) as u32)) as u16;
    let ky = ((((vsif[15] & 0x03) as u32) << 8) | (vsif[16] as u32)) as u16;

    out.tone_mapping_flag = nanc > 0;
    out.knee_x_12 = kx << 2;
    out.knee_y_12 = ky << 2;
    out.num_anchors = nanc as u8;
    for i in 0..nanc {
        out.anchors_10[i] = (vsif[17 + i] as u16) << 2;
    }

    Ok(out)
}

/// Packs [`Hdr10PlusMd`] into a 27-byte CTA-861 App Ver 1 HDR10+ HDMI VSIF payload
/// (`PB1..PB27`, starting with OUI `0x8B, 0x84, 0x90`), bit-exact with
/// `dovi_hdr10plus_pack_vsif27`.
pub fn pack_vsif27(md: &Hdr10PlusMd, out: &mut [u8; VSIF27_LEN]) {
    *out = [0u8; VSIF27_LEN];
    out[..3].copy_from_slice(&HDR10PLUS_OUI);

    let tgt32 = ((md.target_display_max_lum_0001.saturating_add(160_000)) / 320_000).min(31);
    out[3] = ((1u32 << 6) | (tgt32 << 1)) as u8;

    let avg16 = ((md.avg_maxrgb_01.saturating_add(80)) / 160).min(255);
    out[4] = avg16 as u8;

    for i in 0..9 {
        let v01 = if i < (md.num_dist as usize) {
            md.dist_val_01[i]
        } else {
            md.avg_maxrgb_01
        };
        out[5 + i] = ((v01.saturating_add(80)) / 160).min(255) as u8;
    }

    let nanc = if md.tone_mapping_flag {
        (md.num_anchors as usize).min(9)
    } else {
        0
    };
    let kx10 = (((md.knee_x_12 as u32) + 2) >> 2).min(1023);
    let ky10 = (((md.knee_y_12 as u32) + 2) >> 2).min(1023);

    out[14] = (((nanc as u32) << 4) | ((kx10 >> 6) & 0x0f)) as u8;
    out[15] = (((kx10 & 0x3f) << 2) | ((ky10 >> 8) & 0x03)) as u8;
    out[16] = (ky10 & 0xff) as u8;

    for i in 0..nanc {
        let a8 = (((md.anchors_10[i] as u32) + 2) >> 2).min(255);
        out[17 + i] = a8 as u8;
    }
}

/// Computes Dolby Vision L1 `(min_pq, max_pq, avg_pq)` via PQ12-domain trapezoidal
/// quadrature across distribution quantiles, bit-exact with `compute_l1_pq12`.
pub fn compute_l1_pq12(md: &Hdr10PlusMd, src_min_pq: u16) -> L1Summary {
    let mut peak_01 = md.maxscl_01[0].max(md.maxscl_01[1]).max(md.maxscl_01[2]);
    let mut min_pq = src_min_pq;
    let n_dist = (md.num_dist as usize).min(MAX_DIST_PERCENTILES);

    for i in 0..n_dist {
        let pq = pq12_from_01_nits(md.dist_val_01[i]);
        if md.dist_pct[i] <= 1 && pq < min_pq {
            min_pq = pq;
        }
        if md.dist_pct[i] >= 99 {
            peak_01 = md.dist_val_01[i];
        }
    }

    let max_pq = pq12_from_01_nits(peak_01).max(PQ12_100_NITS);

    let mut avg_pq = if n_dist >= 2 {
        let mut area = 0u64;
        let mut w_sum = 0u32;
        let mut prev_p = 0u8;
        let mut prev_pq = min_pq;

        for i in 0..n_dist {
            let cur_p = md.dist_pct[i].min(100);
            let cur_pq = pq12_from_01_nits(md.dist_val_01[i]);
            if cur_p > prev_p {
                let dp = (cur_p - prev_p) as u32;
                area += (dp as u64) * ((prev_pq as u32 + cur_pq as u32) as u64);
                w_sum += dp * 2;
                prev_p = cur_p;
                prev_pq = cur_pq;
            }
        }
        if prev_p < 100 {
            let dp = (100 - prev_p) as u32;
            area += (dp as u64) * ((prev_pq as u32 + max_pq as u32) as u64);
            w_sum += dp * 2;
        }
        if w_sum > 0 {
            ((area + (w_sum / 2) as u64) / (w_sum as u64)) as u16
        } else {
            pq12_from_01_nits(md.avg_maxrgb_01)
        }
    } else {
        pq12_from_01_nits(md.avg_maxrgb_01)
    };

    if min_pq >= max_pq {
        min_pq = if max_pq > 2 { max_pq - 2 } else { 0 };
    }
    if avg_pq <= min_pq {
        avg_pq = min_pq + 1;
    }
    if avg_pq >= max_pq {
        avg_pq = max_pq - 1;
    }

    L1Summary {
        min_pq,
        max_pq,
        avg_pq,
    }
}

/// Evaluates the ST 2094-40 §6.2.4 degree-`N` (`N = num_anchors + 1 <= 16`)
/// normalized Bézier curve `B(t) in [0, 1]` (`P_0 = 0`, `P_i = anchor[i-1]/1023`,
/// `P_N = 1`) at `t_j = j/16` (`j = 0..=16`) in Q16 `[0..65536]` using pure integer
/// De Casteljau.
pub fn eval_bezier_q16(md: &Hdr10PlusMd) -> [i32; 17] {
    let m = (md.num_anchors as usize).min(MAX_BEZIER_ANCHORS);
    let deg = m + 1;

    let mut ctrl = [0i32; MAX_BEZIER_ANCHORS + 2];
    ctrl[0] = 0;
    for i in 0..m {
        ctrl[i + 1] = ((md.anchors_10[i] as i32) << 16) / 1023;
    }
    ctrl[deg] = 65536;

    let mut out = [0i32; 17];
    for j in 0..=16i32 {
        let mut b = ctrl;
        for r in (1..=deg).rev() {
            let w0 = 16 - j;
            for p in 0..r {
                b[p] = (w0 * b[p] + j * b[p + 1] + 8) >> 4;
            }
        }
        out[j as usize] = b[0];
    }
    out
}

/// Samples the full piecewise ST 2094-40 §6.2.4 tone-mapping curve (linear below knee,
/// `O(u) = KP_y + (1 - KP_y) * B((u - KP_x) / (1 - KP_x))` above knee) at `u_k = k/16`
/// (`k = 1..15`) in Q16 `[0..65536]`, bit-exact with `fit_bezier_to_l2`.
pub fn sample_tone_curve_q16(md: &Hdr10PlusMd) -> [i32; 15] {
    if !md.tone_mapping_flag {
        let mut id = [0i32; 15];
        for (idx, dst) in id.iter_mut().enumerate() {
            *dst = ((idx as i32) + 1) << 12;
        }
        return id;
    }

    let curve_y = eval_bezier_q16(md);
    let kx_q16 = ((md.knee_x_12 as i32) << 16) / 4095;
    let ky_q16 = ((md.knee_y_12 as i32) << 16) / 4095;
    let span_x = 65536 - kx_q16;
    let span_y = 65536 - ky_q16;

    let mut y = [0i32; 15];
    for k in 1..=15i32 {
        let u = k << 12;
        let y_bez = if u <= kx_q16 {
            if kx_q16 > 0 {
                (((u as i64) * (ky_q16 as i64)) / (kx_q16 as i64)) as i32
            } else {
                u
            }
        } else if span_x > 0 {
            let t_q16 = ((((u - kx_q16) as i64) << 16) / (span_x as i64)) as i32;
            let idx = (t_q16 >> 12) as usize;
            let frac = t_q16 & 0x0fff;
            let bz = if idx >= 16 {
                curve_y[16]
            } else {
                curve_y[idx] + (((curve_y[idx + 1] - curve_y[idx]) * frac + 2048) >> 12)
            };
            ky_q16 + ((((span_y as i64) * (bz as i64) + 32768) >> 16) as i32)
        } else {
            65536
        };
        y[(k - 1) as usize] = y_bez;
    }
    y
}

/// Evaluates the 3-parameter L2 trim polynomial fit `c0 + c1*(u - 1/2) + c2*u*(1 - u)`
/// at `u_k = k/16` (`k = 1..15`) in Q16 delta units from `(c0_q16, c1_q16, c2_q16)`.
pub fn eval_basis_fit_q16(c0_q16: i32, c1_q16: i32, c2_q16: i32) -> [i32; 15] {
    let mut out = [0i32; 15];
    for k in 1..=15i64 {
        let f1 = ((c1_q16 as i64) * (k - 8) + 8) >> 4;
        let f2 = ((c2_q16 as i64) * k * (16 - k) + 128) >> 8;
        out[(k - 1) as usize] = (c0_q16 as i64 + f1 + f2) as i32;
    }
    out
}

/// Computes the 3 least-squares basis coefficients `(off_q16, slp_q16, pwr_q16)` from a
/// 15-element Q16 curve residual vector `dy_q16` via three 15-tap integer dot products
/// against [`P_OFFSET_Q16`], [`P_SLOPE_Q16`], and [`P_POWER_Q16`].
pub fn fit_basis_coeffs_q16(dy_q16: &[i32; 15]) -> (i32, i32, i32) {
    let mut acc_off = 0i64;
    let mut acc_slp = 0i64;
    let mut acc_pwr = 0i64;
    for k in 0..15 {
        let dy = dy_q16[k] as i64;
        acc_off += (P_OFFSET_Q16[k] as i64) * dy;
        acc_slp += (P_SLOPE_Q16[k] as i64) * dy;
        acc_pwr += (P_POWER_Q16[k] as i64) * dy;
    }
    (
        ((acc_off + 32768) >> 16) as i32,
        ((acc_slp + 32768) >> 16) as i32,
        ((acc_pwr + 32768) >> 16) as i32,
    )
}

/// Fits one Dolby Vision L2 trim block for `target_max_pq`, bit-exact with
/// `fit_bezier_to_l2` in `src/dovi_hdr10plus.c`.
pub fn fit_bezier_to_l2(md: &Hdr10PlusMd, target_max_pq: u16) -> L2Trim {
    let mut out = L2Trim::neutral(target_max_pq);

    if md.color_sat_flag {
        let ds = ((md.color_sat_weight as i32) - 8) * 128;
        out.trim_saturation_gain = (2048 + ds).clamp(0, 4095) as u16;
    }

    if !md.tone_mapping_flag {
        return out;
    }

    let y_bez = sample_tone_curve_q16(md);
    let mut dy = [0i32; 15];
    for k in 1..=15usize {
        dy[k - 1] = y_bez[k - 1] - ((k as i32) << 12);
    }

    let (off_q16, slp_q16, pwr_q16) = fit_basis_coeffs_q16(&dy);

    out.trim_offset = (2048 + ((off_q16 * 2048) >> 16)).clamp(0, 4095) as u16;
    out.trim_slope = (2048 + ((slp_q16 * 2048) >> 16)).clamp(0, 4095) as u16;
    out.trim_power = (2048 + ((pwr_q16 * 1024) >> 16)).clamp(0, 4095) as u16;
    out
}

/// Synthesizes a CMv2.9 Dolby Vision Profile 8.1 RPU (`0x19 .. payload .. CRC32 .. 0x80`
/// with H.265 `0x00 0x00 0x03` emulation prevention and **no unsolicited `L254`**),
/// bit-exact with `dovi_hdr10plus_to_rpu` in `src/dovi_hdr10plus.c`.
pub fn hdr10plus_to_rpu(
    ctx: Option<&mut Hdr10PlusCtx>,
    md: &Hdr10PlusMd,
    out: &mut [u8],
) -> Result<usize, Error> {
    if out.len() < 32 {
        return Err(Error::InvalidArgs);
    }

    let (src_min_pq, src_max_pq) = if md.has_mdcv {
        let mut smin = md.source_min_pq;
        if smin == 0 && md.min_lum_10000 > 0 {
            smin = pq12_from_0001_nits(md.min_lum_10000 as u32);
        }
        let mut smax = md.source_max_pq;
        if smax < PQ12_100_NITS && md.max_lum > 0 {
            let derived = pq12_from_01_nits((md.max_lum as u32) * 10);
            smax = derived.max(PQ12_100_NITS);
        }
        if smax < PQ12_100_NITS {
            smax = PQ12_1000_NITS;
        }
        (smin, smax)
    } else {
        (62u16, PQ12_1000_NITS)
    };

    let l1_raw = compute_l1_pq12(md, src_min_pq);
    let min_pq = l1_raw.min_pq;
    let mut max_pq = l1_raw.max_pq;
    let mut avg_pq = l1_raw.avg_pq;
    let mut scene_refresh = 0u32;

    if let Some(c) = ctx {
        let n_anc = (md.num_anchors as usize).min(MAX_BEZIER_ANCHORS);
        let mut anchor_changed = md.num_anchors != c.prev_num_anchors;
        if !anchor_changed {
            for i in 0..n_anc {
                if md.anchors_10[i] != c.prev_anchors_10[i] {
                    anchor_changed = true;
                    break;
                }
            }
        }

        if !c.valid
            || anchor_changed
            || avg_pq.abs_diff(c.prev_avg_pq) > 128
            || max_pq.abs_diff(c.prev_max_pq) > 256
        {
            scene_refresh = 1;
            c.ema_avg_pq = avg_pq;
            c.ema_max_pq = max_pq;
        } else {
            c.ema_avg_pq = (((c.ema_avg_pq as u32) * 3 + (avg_pq as u32) + 2) >> 2) as u16;
            c.ema_max_pq = (((c.ema_max_pq as u32) * 3 + (max_pq as u32) + 2) >> 2) as u16;
            avg_pq = c.ema_avg_pq;
            max_pq = c.ema_max_pq.max(PQ12_100_NITS);
            if avg_pq <= min_pq {
                avg_pq = min_pq + 1;
            }
            if avg_pq >= max_pq {
                avg_pq = max_pq - 1;
            }
        }

        c.valid = true;
        c.prev_min_pq = min_pq;
        c.prev_max_pq = max_pq;
        c.prev_avg_pq = avg_pq;
        c.prev_num_anchors = md.num_anchors;
        for i in 0..n_anc {
            c.prev_anchors_10[i] = md.anchors_10[i];
        }
    }

    let mut tgt_pq = pq12_from_0001_nits(md.target_display_max_lum_0001);
    if !(PQ12_100_NITS..=3696).contains(&tgt_pq) {
        tgt_pq = PQ12_400_NITS_FALLBACK;
    }

    let l2_disp = fit_bezier_to_l2(md, tgt_pq);
    let mut l2_1000 = fit_bezier_to_l2(md, PQ12_1000_NITS);
    if tgt_pq < PQ12_1000_NITS {
        l2_1000.trim_slope = (l2_disp.trim_slope + L2_TRIM_NEUTRAL) >> 1;
        l2_1000.trim_offset = (l2_disp.trim_offset + L2_TRIM_NEUTRAL) >> 1;
        l2_1000.trim_power = (l2_disp.trim_power + L2_TRIM_NEUTRAL) >> 1;
    }

    let emit_l6 = md.has_mdcv || md.has_cll;
    let nblk = 3u32 + u32::from(emit_l6);

    let mut raw = [0u8; 256];
    let payload_bytes = {
        let mut bw = BitWriter::new(&mut raw[..251]);

        // rpu_data_header: Profile 8.1, 10b BL -> 12b VDR, no residual/EL
        bw.write_u(6, 2)?; // rpu_type = 2
        bw.write_u(11, 18)?; // rpu_format = 18
        bw.write_u(4, 1)?; // vdr_rpu_profile = 1 (P8)
        bw.write_u(4, 0)?; // vdr_rpu_level = 0
        bw.write_bool(true)?; // vdr_seq_info_present_flag
        bw.write_bool(false)?; // chroma_resampling_explicit_filter_flag
        bw.write_u(2, 0)?; // coefficient_data_type = fixed-point
        bw.write_ue(13)?; // coefficient_log2_denom = 13
        bw.write_u(2, 1)?; // vdr_rpu_normalized_idc = 1
        bw.write_bool(false)?; // bl_video_full_range_flag = 0 (limited)
        bw.write_ue(2)?; // bl_bit_depth_minus8 = 2 (10b)
        bw.write_ue(2)?; // el_bit_depth_minus8 = 2 (10b)
        bw.write_ue(4)?; // vdr_bit_depth_minus8 = 4 (12b)
        bw.write_bool(false)?; // spatial_resampling_filter_flag
        bw.write_u(3, 0)?; // reserved_zero_3bits
        bw.write_bool(false)?; // el_spatial_resampling_filter_flag
        bw.write_bool(true)?; // disable_residual_flag = 1 (P8.1)
        bw.write_bool(true)?; // vdr_dm_metadata_present_flag = 1
        bw.write_bool(false)?; // use_prev_vdr_rpu_flag = 0

        // rpu_data_mapping: 2-pivot [0, 1023] order-1 identity across Y/Cb/Cr
        bw.write_ue(0)?; // vdr_rpu_id = 0
        bw.write_ue(0)?; // mapping_color_space = 0
        bw.write_ue(0)?; // mapping_chroma_format_idc = 0
        for _ in 0..3 {
            bw.write_ue(0)?; // num_pivots_minus2 = 0 (2 pivots)
            bw.write_u(10, 0)?; // pivot[0] = 0
            bw.write_u(10, 1023)?; // pivot[1] = 1023
        }
        bw.write_ue(0)?; // num_x_partitions_minus1 = 0
        bw.write_ue(0)?; // num_y_partitions_minus1 = 0
        for _ in 0..3 {
            bw.write_ue(0)?; // mapping_idc = 0 (polynomial)
            bw.write_ue(0)?; // poly_order_minus1 = 0 (order 1)
            bw.write_bool(false)?; // linear_interp_flag = 0
            bw.write_se(0)?; // c0_int = 0
            bw.write_u(13, 0)?; // c0_frac = 0
            bw.write_se(1)?; // c1_int = 1
            bw.write_u(13, 0)?; // c1_frac = 0
        }

        // vdr_dm_data_payload: BT.2020 NCLS limited-range 12-bit PQ
        bw.write_ue(0)?; // affected_dm_metadata_id
        bw.write_ue(0)?; // current_dm_metadata_id
        bw.write_ue(scene_refresh)?;
        for &c in &P81_BT2020_YCC_TO_RGB_Q13 {
            bw.write_u(16, (c as u16) as u32)?;
        }
        for &o in &P81_BT2020_YCC_TO_RGB_OFF {
            bw.write_u(32, o)?;
        }
        for &c in &P81_BT2020_RGB_TO_LMS_Q14 {
            bw.write_u(16, (c as u16) as u32)?;
        }

        bw.write_u(16, 65535)?; // signal_eotf = PQ
        bw.write_u(16, 0)?; // signal_eotf_param0
        bw.write_u(16, 0)?; // signal_eotf_param1
        bw.write_u(32, 0)?; // signal_eotf_param2
        bw.write_u(5, 12)?; // signal_bit_depth = 12
        bw.write_u(2, 0)?; // signal_color_space = YCbCr
        bw.write_u(2, 0)?; // signal_chroma_format = 4:2:0
        bw.write_u(2, 0)?; // signal_full_range_flag = limited
        bw.write_u(12, src_min_pq as u32)?;
        bw.write_u(12, src_max_pq as u32)?;
        bw.write_u(10, 42)?; // source_diagonal

        // CMv2.9 extension blocks (no unsolicited L254)
        bw.write_ue(nblk)?;
        bw.align_byte_zero()?;

        // Block 0: L1 (ext_len = 5 bytes = 40 bits: 3x12 + 4 pad)
        bw.write_ue(5)?;
        bw.write_u(8, 1)?;
        bw.write_u(12, min_pq as u32)?;
        bw.write_u(12, max_pq as u32)?;
        bw.write_u(12, avg_pq as u32)?;
        bw.write_u(4, 0)?;

        // Block 1: L2 for ST 2094-40 target display (ext_len = 11 bytes = 88 bits)
        bw.write_ue(11)?;
        bw.write_u(8, 2)?;
        bw.write_u(12, l2_disp.target_max_pq as u32)?;
        bw.write_u(12, l2_disp.trim_slope as u32)?;
        bw.write_u(12, l2_disp.trim_offset as u32)?;
        bw.write_u(12, l2_disp.trim_power as u32)?;
        bw.write_u(12, l2_disp.trim_chroma_weight as u32)?;
        bw.write_u(12, l2_disp.trim_saturation_gain as u32)?;
        bw.write_u(12, l2_disp.ms_weight as u32)?;
        bw.write_u(4, 0)?;

        // Block 2: L2 for 1000-nit reference target (ext_len = 11 bytes = 88 bits)
        bw.write_ue(11)?;
        bw.write_u(8, 2)?;
        bw.write_u(12, l2_1000.target_max_pq as u32)?;
        bw.write_u(12, l2_1000.trim_slope as u32)?;
        bw.write_u(12, l2_1000.trim_offset as u32)?;
        bw.write_u(12, l2_1000.trim_power as u32)?;
        bw.write_u(12, l2_1000.trim_chroma_weight as u32)?;
        bw.write_u(12, l2_1000.trim_saturation_gain as u32)?;
        bw.write_u(12, l2_1000.ms_weight as u32)?;
        bw.write_u(4, 0)?;

        // Optional Block 3: L6 HDR10 static mastering/CLL (ext_len = 8 bytes)
        if emit_l6 {
            bw.write_ue(8)?;
            bw.write_u(8, 6)?;
            bw.write_u(16, if md.max_lum != 0 { md.max_lum } else { 1000 } as u32)?;
            bw.write_u(
                16,
                if md.min_lum_10000 != 0 {
                    md.min_lum_10000
                } else {
                    50
                } as u32,
            )?;
            bw.write_u(16, md.max_cll as u32)?;
            bw.write_u(16, md.max_fall as u32)?;
        }

        bw.align_byte_zero()?;
        bw.byte_len()
    };

    let crc = crc32_mpeg2(&raw[..payload_bytes], 0);
    let crc_bytes = crc.to_be_bytes();
    raw[payload_bytes..payload_bytes + 4].copy_from_slice(&crc_bytes);
    raw[payload_bytes + 4] = 0x80;

    out[0] = 0x19;
    let escaped = insert_emulation(&raw[..payload_bytes + 5], &mut out[1..])?;
    Ok(1 + escaped)
}
