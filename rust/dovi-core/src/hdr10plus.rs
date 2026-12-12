// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room `#![no_std]` integer-only HDR10+ (SMPTE ST 2094-40) to Dolby Vision
//! Profile 8.1 (CMv2.9, 2-L2) dynamic metadata converter.
//!
//! Zero floating-point arithmetic, zero heap allocation, and zero runtime matrix
//! inversion:
//! - Parses both full-precision ITU-T T.35 ST 2094-40 payloads (HEVC SEI type 4 /
//!   AV1 OBU) and 27-byte CTA-861 HDR10+ HDMI VSIF blobs (`OUI 0x90848b`).
//! - Computes L1 (`min_pq`, `max_pq`, `avg_pq`) via 10-percentile PQ12 trapezoidal
//!   quadrature with stateful shot-boundary hysteresis (`scene_refresh_flag`) and
//!   intra-shot EMA smoothing.
//! - Fits Dolby Vision L2 creative trims `(trim_offset, trim_slope, trim_power)`
//!   using Q16 integer De Casteljau Bézier evaluation and three 15-tap integer dot
//!   products against the compile-time 3x15 Moore-Penrose pseudoinverse of basis
//!   `{1, u - 1/2, u(1 - u)}` at `u_k = k/16` (`k = 1..15`).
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
pub const MAX_P81_RPU_BYTES: usize = 256;
/// Length of a CTA-861 App Ver 1 HDR10+ HDMI VSIF payload (`PB1..PB27`).
pub const VSIF27_LEN: usize = 27;

/// IEEE OUI `0x90848b` (HDR10+ Technologies, LLC) in little-endian HDMI VSIF order.
pub const HDR10PLUS_OUI: [u8; 3] = [0x8b, 0x84, 0x90];
/// 6-byte ITU-T T.35 ST 2094-40 header (`country=0xB5, provider=0x003C, oriented=0x0001, app_id=0x04`).
pub const T35_HEADER: [u8; 6] = [0xb5, 0x00, 0x3c, 0x00, 0x01, 0x04];

/// Default targeted system display maximum luminance (`400 cd/m^2` in `0.0001 cd/m^2` units).
pub const DEFAULT_TARGET_DISPLAY_LUM_X10000: u32 = 4_000_000;
/// Dolby CM floor for L1 `max_pq` (`100 cd/m^2` in 12-bit ST 2084 PQ).
pub const PQ12_100_NITS: u16 = 2081;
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

/// Parsed Window-0 HDR10+ (SMPTE ST 2094-40) dynamic metadata.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Hdr10PlusMeta {
    pub application_version: u8,
    pub num_windows: u8,
    /// Targeted system display maximum luminance in `0.0001 cd/m^2` units.
    pub targeted_system_display_max_lum_x10000: u32,
    /// Maximum scene color light level `(R, G, B)` in `0.1 cd/m^2` units.
    pub maxscl: [u32; 3],
    /// Average maxRGB in `0.1 cd/m^2` units.
    pub average_maxrgb: u32,
    pub num_dist_percentiles: u8,
    pub dist_percentages: [u8; MAX_DIST_PERCENTILES],
    /// Quantile luminance values in `0.1 cd/m^2` units.
    pub dist_percentiles: [u32; MAX_DIST_PERCENTILES],
    pub fraction_bright_pixels: u16,
    pub tone_mapping_flag: bool,
    /// Normalized knee point X in `[0..4095]`.
    pub knee_point_x: u16,
    /// Normalized knee point Y in `[0..4095]`.
    pub knee_point_y: u16,
    pub num_bezier_anchors: u8,
    /// Normalized intermediate Bézier curve anchors in `[0..1023]`.
    pub bezier_anchors: [u16; MAX_BEZIER_ANCHORS],
    pub color_saturation_mapping_flag: bool,
    /// Color saturation weight (`scale 1/8`, `8 = 1.0`).
    pub color_saturation_weight: u8,
    pub graphics_overlay_flag: bool,
    pub no_delay_flag: bool,
}

impl Default for Hdr10PlusMeta {
    fn default() -> Self {
        Self {
            application_version: 1,
            num_windows: 1,
            targeted_system_display_max_lum_x10000: DEFAULT_TARGET_DISPLAY_LUM_X10000,
            maxscl: [0; 3],
            average_maxrgb: 0,
            num_dist_percentiles: 0,
            dist_percentages: [0; MAX_DIST_PERCENTILES],
            dist_percentiles: [0; MAX_DIST_PERCENTILES],
            fraction_bright_pixels: 0,
            tone_mapping_flag: false,
            knee_point_x: 0,
            knee_point_y: 0,
            num_bezier_anchors: 0,
            bezier_anchors: [0; MAX_BEZIER_ANCHORS],
            color_saturation_mapping_flag: false,
            color_saturation_weight: 8,
            graphics_overlay_flag: false,
            no_delay_flag: false,
        }
    }
}

/// Optional sticky static HDR10 mastering display (SEI 137) and content light level (SEI 144)
/// metadata used to anchor L1 `min_pq`, `source_min/max_pq`, and optional CMv2.9 L6 block.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct MasteringContext {
    pub source_min_pq: u16,
    pub source_max_pq: u16,
    pub source_diagonal: u16,
    pub has_l6: bool,
    /// Mastering display max luminance in `1 cd/m^2` units (L6 field 0).
    pub max_display_mastering_lum: u16,
    /// Mastering display min luminance in `0.0001 cd/m^2` units (L6 field 1).
    pub min_display_mastering_lum: u16,
    /// Maximum Content Light Level (`MaxCLL`) in `1 cd/m^2` units (L6 field 2).
    pub max_cll: u16,
    /// Maximum Frame-Average Light Level (`MaxFALL`) in `1 cd/m^2` units (L6 field 3).
    pub max_fall: u16,
}

impl Default for MasteringContext {
    fn default() -> Self {
        Self {
            source_min_pq: 0,
            source_max_pq: PQ12_1000_NITS,
            source_diagonal: 42,
            has_l6: false,
            max_display_mastering_lum: 1000,
            min_display_mastering_lum: 50,
            max_cll: 0,
            max_fall: 0,
        }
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

/// Summary returned by [`Hdr10PlusConverter`] alongside the packed Profile 8.1 RPU bytes.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Hdr10PlusConverted {
    pub scene_refresh_flag: u8,
    pub l1: L1Summary,
    pub l2: [L2Trim; 2],
    pub num_l2: u8,
    pub rpu_len: usize,
}

#[inline]
fn round_shift_right(val: i64, shift: u32) -> i64 {
    let half = 1i64 << (shift - 1);
    if val >= 0 {
        (val + half) >> shift
    } else {
        -(((-val) + half) >> shift)
    }
}

/// Converts luminance in `0.1 cd/m^2` units (`0..=100_000`) to 12-bit ST 2084 PQ `[0..4095]`.
#[inline]
pub fn tenth_nits_to_pq12(lum_0p1_nit: u32) -> u16 {
    let clamped = lum_0p1_nit.min(100_000) as u64;
    let lum_q18 = ((clamped << 18) + 5) / 10;
    l_to_pq12(lum_q18 as u32)
}

/// Converts luminance in `0.0001 cd/m^2` units (`0..=100_000_000`) to 12-bit ST 2084 PQ `[0..4095]`.
#[inline]
pub fn nits_x10000_to_pq12(lum_x10000: u32) -> u16 {
    let clamped = lum_x10000.min(100_000_000) as u64;
    let lum_q18 = ((clamped << 18) + 5_000) / 10_000;
    l_to_pq12(lum_q18 as u32)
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
        self.write_u(1, if v { 1 } else { 0 })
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
        (self.bit_pos + 7) >> 3
    }
}

/// Parses a clean (RBSP) ITU-T T.35 SMPTE ST 2094-40 payload starting with
/// `B5 00 3C 00 01 04`.
pub fn parse_t35(payload: &[u8]) -> Result<Hdr10PlusMeta, Error> {
    if payload.len() < 8 {
        return Err(Error::Truncated);
    }
    if payload[..6] != T35_HEADER {
        return Err(Error::Framing);
    }

    let app_ver = payload[6];
    if app_ver > 1 {
        return Err(Error::OutOfRange);
    }

    let mut bs = BitReader::new(&payload[7..], (payload.len() - 7) * 8);
    let num_windows = bs.read_u(2)? as u8;
    if num_windows == 0 || num_windows > 3 {
        return Err(Error::OutOfRange);
    }

    // Skip window geometry descriptors for windows 1..num_windows (Window 0 is full frame)
    for _ in 1..num_windows {
        bs.skip(16 * 4)?; // upper_left_x/y, lower_right_x/y
        bs.skip(16 * 2)?; // center_of_ellipse_x/y
        bs.skip(8)?; // rotation_angle
        bs.skip(16 * 3)?; // semimajor_internal, semimajor_external, semiminor_external
        bs.skip(1)?; // overlap_process_option
    }

    let raw_target_lum = bs.read_u(27)?;
    // ST 2094-40 streams encode target display luminance as 1 cd/m^2 (<= 10_000,
    // e.g. 400 = 400 nits in FFmpeg/hdr10plus_tool) or 0.0001 cd/m^2 (> 10_000).
    let target_lum_x10000 = if raw_target_lum == 0 {
        DEFAULT_TARGET_DISPLAY_LUM_X10000
    } else if raw_target_lum <= 10_000 {
        raw_target_lum * 10_000
    } else {
        raw_target_lum.min(100_000_000)
    };

    if bs.read_bool()? {
        let rows = bs.read_u(5)? as usize;
        let cols = bs.read_u(5)? as usize;
        if !(2..=25).contains(&rows) || !(2..=25).contains(&cols) {
            return Err(Error::OutOfRange);
        }
        bs.skip(rows * cols * 4)?;
    }

    let mut meta = Hdr10PlusMeta {
        application_version: app_ver,
        num_windows,
        targeted_system_display_max_lum_x10000: target_lum_x10000,
        ..Hdr10PlusMeta::default()
    };

    for w in 0..num_windows {
        let maxscl = [bs.read_u(17)?, bs.read_u(17)?, bs.read_u(17)?];
        let avg_maxrgb = bs.read_u(17)?;
        let num_dist = bs.read_u(4)? as usize;
        if num_dist > MAX_DIST_PERCENTILES {
            return Err(Error::OutOfRange);
        }
        let mut pcts = [0u8; MAX_DIST_PERCENTILES];
        let mut vals = [0u32; MAX_DIST_PERCENTILES];
        for i in 0..num_dist {
            let p = bs.read_u(7)? as u8;
            if p > 100 {
                return Err(Error::OutOfRange);
            }
            pcts[i] = p;
            vals[i] = bs.read_u(17)?;
        }
        let frac_bright = bs.read_u(10)? as u16;

        if w == 0 {
            meta.maxscl = maxscl;
            meta.average_maxrgb = avg_maxrgb;
            meta.num_dist_percentiles = num_dist as u8;
            meta.dist_percentages = pcts;
            meta.dist_percentiles = vals;
            meta.fraction_bright_pixels = frac_bright;
        }
    }

    if bs.read_bool()? {
        let rows = bs.read_u(5)? as usize;
        let cols = bs.read_u(5)? as usize;
        if !(2..=25).contains(&rows) || !(2..=25).contains(&cols) {
            return Err(Error::OutOfRange);
        }
        bs.skip(rows * cols * 4)?;
    }

    for w in 0..num_windows {
        let tm_flag = bs.read_bool()?;
        let mut kx = 0u16;
        let mut ky = 0u16;
        let mut n_anch = 0u8;
        let mut anchors = [0u16; MAX_BEZIER_ANCHORS];
        if tm_flag {
            kx = bs.read_u(12)? as u16;
            ky = bs.read_u(12)? as u16;
            let count = bs.read_u(4)? as usize;
            if count > MAX_BEZIER_ANCHORS {
                return Err(Error::OutOfRange);
            }
            n_anch = count as u8;
            for anchor in anchors.iter_mut().take(count) {
                *anchor = bs.read_u(10)? as u16;
            }
        }
        let sat_flag = bs.read_bool()?;
        let sat_weight = if sat_flag { bs.read_u(6)? as u8 } else { 8 };

        if w == 0 {
            meta.tone_mapping_flag = tm_flag;
            meta.knee_point_x = kx;
            meta.knee_point_y = ky;
            meta.num_bezier_anchors = n_anch;
            meta.bezier_anchors = anchors;
            meta.color_saturation_mapping_flag = sat_flag;
            meta.color_saturation_weight = sat_weight;
        }
    }

    Ok(meta)
}

/// Strips H.265 `0x00 0x00 0x03` emulation-prevention bytes from an EBSP T.35
/// payload and parses ST 2094-40 metadata.
pub fn parse_t35_epb(ebsp: &[u8]) -> Result<Hdr10PlusMeta, Error> {
    let mut rbsp = [0u8; 512];
    let n = strip_emulation(ebsp, &mut rbsp)?;
    parse_t35(&rbsp[..n])
}

/// Parses a 27-byte CTA-861 App Ver 1 HDR10+ HDMI VSIF payload (`PB1..PB27`,
/// starting with OUI `0x8B, 0x84, 0x90`).
pub fn parse_vsif27(vsif: &[u8]) -> Result<Hdr10PlusMeta, Error> {
    if vsif.len() < VSIF27_LEN {
        return Err(Error::Truncated);
    }
    if vsif[..3] != HDR10PLUS_OUI {
        return Err(Error::Framing);
    }

    let pb4 = vsif[3];
    let app_ver = (pb4 >> 6) & 0x03;
    if app_ver > 1 {
        return Err(Error::OutOfRange);
    }
    let target_code = ((pb4 >> 1) & 0x1f) as u32;
    let target_lum_x10000 = if target_code == 0 {
        DEFAULT_TARGET_DISPLAY_LUM_X10000
    } else {
        target_code * 32 * 10_000
    };

    // PB5: average_maxrgb in 16 cd/m^2 increments (= 160 in 0.1 cd/m^2 units)
    let avg_maxrgb = (vsif[4] as u32) * 160;

    let mut pcts = [0u8; MAX_DIST_PERCENTILES];
    let mut vals = [0u32; MAX_DIST_PERCENTILES];
    for i in 0..9 {
        pcts[i] = VSIF27_PERCENTAGES[i];
        vals[i] = (vsif[5 + i] as u32) * 160;
    }
    let peak_d99 = vals[8];

    // PB15..PB17: num_bezier_anchors[7:4] + 10-bit knee_point_x + 10-bit knee_point_y
    let n_anch = (vsif[14] >> 4) & 0x0f;
    if n_anch > 9 {
        return Err(Error::OutOfRange);
    }
    let kx10 = (((vsif[14] & 0x0f) as u16) << 6) | ((vsif[15] >> 2) as u16);
    let ky10 = (((vsif[15] & 0x03) as u16) << 8) | (vsif[16] as u16);
    // Expand 10-bit [0..1023] -> 12-bit [0..4095] via exact bit replication
    let kx12 = (kx10 << 2) | (kx10 >> 8);
    let ky12 = (ky10 << 2) | (ky10 >> 8);

    let mut anchors = [0u16; MAX_BEZIER_ANCHORS];
    for i in 0..(n_anch as usize) {
        let a8 = vsif[17 + i] as u16;
        // Expand 8-bit [0..255] -> 10-bit [0..1023]
        anchors[i] = (a8 << 2) | (a8 >> 6);
    }

    let pb27 = vsif[26];
    let tm_flag = n_anch > 0 || kx10 > 0 || ky10 > 0;

    Ok(Hdr10PlusMeta {
        application_version: app_ver,
        num_windows: 1,
        targeted_system_display_max_lum_x10000: target_lum_x10000,
        maxscl: [peak_d99, peak_d99, peak_d99],
        average_maxrgb: avg_maxrgb,
        num_dist_percentiles: 9,
        dist_percentages: pcts,
        dist_percentiles: vals,
        fraction_bright_pixels: 0,
        tone_mapping_flag: tm_flag,
        knee_point_x: kx12,
        knee_point_y: ky12,
        num_bezier_anchors: n_anch,
        bezier_anchors: anchors,
        color_saturation_mapping_flag: false,
        color_saturation_weight: 8,
        graphics_overlay_flag: (pb27 & 0x80) != 0,
        no_delay_flag: (pb27 & 0x40) != 0,
    })
}

/// Packs [`Hdr10PlusMeta`] into a 27-byte CTA-861 App Ver 1 HDR10+ HDMI VSIF payload
/// (`PB1..PB27`, starting with OUI `0x8B, 0x84, 0x90`).
pub fn pack_vsif27(meta: &Hdr10PlusMeta, out: &mut [u8; VSIF27_LEN]) {
    *out = [0u8; VSIF27_LEN];
    out[..3].copy_from_slice(&HDR10PLUS_OUI);

    let target_nits = (meta.targeted_system_display_max_lum_x10000 + 5_000) / 10_000;
    let target_code = ((target_nits + 16) / 32).min(31) as u8;
    out[3] = ((meta.application_version & 0x03) << 6) | ((target_code & 0x1f) << 1);

    out[4] = ((meta.average_maxrgb + 80) / 160).min(255) as u8;

    let n_dist = (meta.num_dist_percentiles as usize).min(MAX_DIST_PERCENTILES);
    for (slot, &target_pct) in VSIF27_PERCENTAGES.iter().enumerate() {
        let mut best_val = 0u32;
        let mut best_diff = u8::MAX;
        for i in 0..n_dist {
            let diff = meta.dist_percentages[i].abs_diff(target_pct);
            if diff < best_diff {
                best_diff = diff;
                best_val = meta.dist_percentiles[i];
            }
        }
        out[5 + slot] = ((best_val + 80) / 160).min(255) as u8;
    }

    if meta.tone_mapping_flag {
        let n_anch = (meta.num_bezier_anchors as usize).min(9);
        let kx10 = (meta.knee_point_x >> 2).min(1023);
        let ky10 = (meta.knee_point_y >> 2).min(1023);
        out[14] = ((n_anch as u8) << 4) | ((kx10 >> 6) as u8 & 0x0f);
        out[15] = (((kx10 & 0x3f) as u8) << 2) | ((ky10 >> 8) as u8 & 0x03);
        out[16] = (ky10 & 0xff) as u8;
        for i in 0..n_anch {
            out[17 + i] = (meta.bezier_anchors[i] >> 2).min(255) as u8;
        }
    }

    let mut pb27 = 0u8;
    if meta.graphics_overlay_flag {
        pb27 |= 0x80;
    }
    if meta.no_delay_flag {
        pb27 |= 0x40;
    }
    out[26] = pb27;
}

/// Computes Dolby Vision L1 `(min_pq, max_pq, avg_pq)` from ST 2094-40 metadata using
/// PQ12-domain trapezoidal quadrature across the distribution quantiles.
pub fn compute_l1(meta: &Hdr10PlusMeta, mastering: &MasteringContext) -> L1Summary {
    let n_dist = (meta.num_dist_percentiles as usize).min(MAX_DIST_PERCENTILES);

    // Collect and sort (percentage, lum_0p1_nit) pairs by ascending percentage
    let mut pairs = [(0u8, 0u32); MAX_DIST_PERCENTILES];
    for i in 0..n_dist {
        pairs[i] = (meta.dist_percentages[i].min(100), meta.dist_percentiles[i]);
    }
    for i in 1..n_dist {
        let key = pairs[i];
        let mut j = i;
        while j > 0 && pairs[j - 1].0 > key.0 {
            pairs[j] = pairs[j - 1];
            j -= 1;
        }
        pairs[j] = key;
    }

    // max_pq: prefer histogram 99 (99.98%), else max(maxscl[0..3]), floored at 2081 (100 nits)
    let mut peak_0p1 = None;
    for &(p, v) in pairs.iter().take(n_dist) {
        if p >= 99 {
            peak_0p1 = Some(v);
        }
    }
    let peak_val = match peak_0p1 {
        Some(v) if v > 0 => v,
        _ => {
            let maxscl_peak = meta.maxscl[0].max(meta.maxscl[1]).max(meta.maxscl[2]);
            if maxscl_peak > 0 {
                maxscl_peak
            } else if n_dist > 0 {
                pairs[n_dist - 1].1
            } else {
                meta.average_maxrgb
            }
        }
    };
    let max_pq = tenth_nits_to_pq12(peak_val).clamp(PQ12_100_NITS, 4095);

    // min_pq: min(source_min_pq, PQ12(L_1%)) so dark starfields never crush 0..1% blacks
    let src_min = mastering.source_min_pq.min(4095);
    let mut min_pq = src_min;
    for &(p, v) in pairs.iter().take(n_dist) {
        if p <= 5 {
            let p1_pq = tenth_nits_to_pq12(v);
            min_pq = min_pq.min(p1_pq);
            break;
        }
    }
    if min_pq > max_pq.saturating_sub(2) {
        min_pq = max_pq.saturating_sub(2);
    }

    // avg_pq: PQ-domain trapezoidal quadrature over [0, 10000] basis points (99 -> 9998)
    let raw_avg_pq = if n_dist >= 2 {
        let mut q = [0u32; MAX_DIST_PERCENTILES + 2];
        let mut y = [0u32; MAX_DIST_PERCENTILES + 2];
        let mut m = 0usize;

        q[m] = 0;
        y[m] = min_pq as u32;
        m += 1;

        for &(p, v) in pairs.iter().take(n_dist) {
            let bp = if p == 99 { 9998u32 } else { (p as u32) * 100 };
            let pq = tenth_nits_to_pq12(v) as u32;
            if bp == q[m - 1] {
                y[m - 1] = pq;
            } else {
                q[m] = bp;
                y[m] = pq;
                m += 1;
            }
        }
        if q[m - 1] < 10_000 {
            q[m] = 10_000;
            y[m] = max_pq as u32;
            m += 1;
        }

        let mut area_x2 = 0u64;
        for i in 0..(m - 1) {
            let dq = (q[i + 1] - q[i]) as u64;
            let y_sum = (y[i] + y[i + 1]) as u64;
            area_x2 += dq * y_sum;
        }
        ((area_x2 + 10_000) / 20_000) as u16
    } else {
        tenth_nits_to_pq12(meta.average_maxrgb)
    };

    let avg_pq = raw_avg_pq.clamp(min_pq.saturating_add(1), max_pq.saturating_sub(1));

    L1Summary {
        min_pq,
        max_pq,
        avg_pq,
    }
}

/// Evaluates the ST 2094-40 §6.2.4 degree-`N` (`N = num_bezier_anchors + 1 <= 16`)
/// normalized Bézier curve `B(t) in [0, 1]` (`P_0 = 0`, `P_i = anchor[i-1]/1023`,
/// `P_N = 1`) at `t_j = j/16` (`j = 0..=16`) in Q16 `[0..65536]` using pure integer
/// De Casteljau.
pub fn eval_bezier_q16(meta: &Hdr10PlusMeta) -> [u32; 17] {
    let m = (meta.num_bezier_anchors as usize).min(MAX_BEZIER_ANCHORS);
    let deg = m + 1;

    let mut ctrl = [0u32; MAX_BEZIER_ANCHORS + 2];
    ctrl[0] = 0;
    for i in 0..m {
        let a = meta.bezier_anchors[i].min(1023) as u64;
        ctrl[i + 1] = (((a << 16) + 511) / 1023) as u32;
    }
    ctrl[deg] = 65536;

    let mut out = [0u32; 17];
    for j in 0..=16u32 {
        let mut b = ctrl;
        for r in 1..=deg {
            let w0 = 16 - j;
            for p in 0..=(deg - r) {
                b[p] = (w0 * b[p] + j * b[p + 1] + 8) >> 4;
            }
        }
        out[j as usize] = b[0].min(65536);
    }
    out
}

/// Samples the full piecewise ST 2094-40 §6.2.4 tone-mapping curve (linear below knee,
/// `O(u) = KP_y + (1 - KP_y) * B((u - KP_x) / (1 - KP_x))` above knee) at `u_k = k/16`
/// (`k = 1..15`) in Q16 `[0..65536]`.
pub fn sample_tone_curve_q16(meta: &Hdr10PlusMeta) -> [u32; 15] {
    if !meta.tone_mapping_flag {
        let mut id = [0u32; 15];
        for (idx, dst) in id.iter_mut().enumerate() {
            *dst = ((idx as u32) + 1) * 4096;
        }
        return id;
    }

    let kx_q16 = ((((meta.knee_point_x.min(4095) as u64) << 16) + 2047) / 4095) as u32;
    let ky_q16 = ((((meta.knee_point_y.min(4095) as u64) << 16) + 2047) / 4095) as u32;
    let bez = eval_bezier_q16(meta);

    let mut y = [0u32; 15];
    for k in 1..=15u32 {
        let uk_q16 = k * 4096;
        let val = if uk_q16 <= kx_q16 {
            if kx_q16 == 0 {
                0
            } else {
                (((uk_q16 as u64) * (ky_q16 as u64) + ((kx_q16 as u64) >> 1)) / (kx_q16 as u64))
                    as u32
            }
        } else {
            let denom = (65536 - kx_q16) as u64;
            let t_q16 = (((uk_q16 - kx_q16) as u64) << 16) / denom;
            let seg = ((t_q16 >> 12) as usize).min(15);
            let frac = (t_q16 & 0x0fff) as i64;
            let a = bez[seg] as i64;
            let b = bez[seg + 1] as i64;
            let interp = (a + round_shift_right((b - a) * frac, 12)).clamp(0, 65536) as u64;
            ky_q16 + ((((65536 - ky_q16) as u64) * interp + 32768) >> 16) as u32
        };
        y[(k - 1) as usize] = val.min(65536);
    }
    y
}

/// Samples the neutral Dolby Vision Hermite L1 baseline curve (matching `tm_lut::fill_tm_lut`)
/// normalized onto Q16 `[0..65536]` at `u_k = k/16` (`k = 1..15`).
pub fn sample_hermite_base_q16(
    src_min_pq: u16,
    src_max_pq: u16,
    tgt_min_pq: u16,
    tgt_max_pq: u16,
) -> [u32; 15] {
    let mut out = [0u32; 15];
    if src_max_pq <= src_min_pq || tgt_max_pq <= tgt_min_pq || src_max_pq <= tgt_max_pq {
        for (idx, dst) in out.iter_mut().enumerate() {
            *dst = ((idx as u32) + 1) * 4096;
        }
        return out;
    }

    let s_min = src_min_pq as u64;
    let s_max = src_max_pq as u64;
    let t_min = tgt_min_pq as u64;
    let t_max = tgt_max_pq as u64;
    let s_span = s_max - s_min;
    let t_span = t_max - t_min;
    let knee = (t_min + (t_span * 3) / 4).max(s_min);

    for k in 1..=15u64 {
        let uk_q16 = k * 4096;
        let x = s_min + ((s_span * uk_q16 + 32768) >> 16);
        let y_pq = if x <= t_min {
            t_min
        } else if x <= knee || s_max <= knee {
            x.min(t_max)
        } else if x >= s_max {
            t_max
        } else {
            let dx = s_max - knee;
            let u_q12 = ((x - knee) << 12) / dx;
            let u2 = (u_q12 * u_q12) >> 12;
            let u3 = (u2 * u_q12) >> 12;
            let h00 = (2 * u3) as i64 - (3 * u2) as i64 + 4096;
            let h10 = (u3 as i64) - (2 * u2) as i64 + (u_q12 as i64);
            let h01 = (3 * u2) as i64 - (2 * u3) as i64;
            let val = (h00 * (knee as i64) + h10 * (dx as i64) + h01 * (t_max as i64) + 2048) >> 12;
            val.clamp(t_min as i64, t_max as i64) as u64
        };
        let norm_q16 = (((y_pq - t_min) << 16) + (t_span >> 1)) / t_span;
        out[(k - 1) as usize] = norm_q16.min(65536) as u32;
    }
    out
}

/// Evaluates the 3-parameter L2 trim polynomial fit `c0 + c1*(u - 1/2) + c2*u*(1 - u)`
/// at `u_k = k/16` (`k = 1..15`) in Q16 delta units from `(c0_q16, c1_q16, c2_q16)`.
pub fn eval_basis_fit_q16(c0_q16: i32, c1_q16: i32, c2_q16: i32) -> [i32; 15] {
    let mut out = [0i32; 15];
    for k in 1..=15i64 {
        // u_k = k / 16 -> u_k - 1/2 = (k - 8) / 16, u_k*(1 - u_k) = k*(16 - k) / 256
        let f1 = round_shift_right((c1_q16 as i64) * (k - 8), 4);
        let f2 = round_shift_right((c2_q16 as i64) * k * (16 - k), 8);
        out[(k - 1) as usize] = (c0_q16 as i64 + f1 + f2) as i32;
    }
    out
}

/// Computes the 3 least-squares basis coefficients `(c0_q16, c1_q16, c2_q16)` from a
/// 15-element Q16 curve residual vector `dy_q16` via three 15-tap integer dot products
/// against [`P_OFFSET_Q16`], [`P_SLOPE_Q16`], and [`P_POWER_Q16`].
pub fn fit_basis_coeffs_q16(dy_q16: &[i32; 15]) -> (i32, i32, i32) {
    let mut acc0 = 0i64;
    let mut acc1 = 0i64;
    let mut acc2 = 0i64;
    for k in 0..15 {
        let dy = dy_q16[k] as i64;
        acc0 += (P_OFFSET_Q16[k] as i64) * dy;
        acc1 += (P_SLOPE_Q16[k] as i64) * dy;
        acc2 += (P_POWER_Q16[k] as i64) * dy;
    }
    (
        round_shift_right(acc0, 16) as i32,
        round_shift_right(acc1, 16) as i32,
        round_shift_right(acc2, 16) as i32,
    )
}

#[inline]
fn scale_trim_toward_neutral(trim: u16, num: u32, den: u32) -> u16 {
    if den == 0 || num == 0 {
        return L2_TRIM_NEUTRAL;
    }
    let delta = (trim as i64) - (L2_TRIM_NEUTRAL as i64);
    let scaled = if delta >= 0 {
        (delta * (num as i64) + ((den as i64) >> 1)) / (den as i64)
    } else {
        -((-delta * (num as i64) + ((den as i64) >> 1)) / (den as i64))
    };
    (L2_TRIM_NEUTRAL as i64 + scaled).clamp(0, 4095) as u16
}

/// Fits two Dolby Vision CMv2.9 L2 trim blocks (`target_max_pq = PQ12(T_disp)` and
/// `3079` = 1000 nits, or `2081` if `PQ12(T_disp) == 3079`) with zero floats and zero
/// runtime matrix inversion.
pub fn fit_l2_trims(meta: &Hdr10PlusMeta, l1: &L1Summary, tgt_min_pq: u16) -> [L2Trim; 2] {
    let t_disp_pq = nits_x10000_to_pq12(meta.targeted_system_display_max_lum_x10000)
        .clamp(PQ12_100_NITS, 4095);
    let t_second_pq = if t_disp_pq == PQ12_1000_NITS {
        PQ12_100_NITS
    } else {
        PQ12_1000_NITS
    };

    let sat_gain = if meta.color_saturation_mapping_flag {
        (L2_TRIM_NEUTRAL as i32 + (meta.color_saturation_weight as i32 - 8) * 128).clamp(0, 4095)
            as u16
    } else {
        L2_TRIM_NEUTRAL
    };

    let mut primary = L2Trim {
        target_max_pq: t_disp_pq,
        trim_saturation_gain: sat_gain,
        ..L2Trim::neutral(t_disp_pq)
    };

    if meta.tone_mapping_flag {
        let y_bez = sample_tone_curve_q16(meta);
        let y_base = sample_hermite_base_q16(l1.min_pq, l1.max_pq, tgt_min_pq, t_disp_pq);
        let mut dy_q16 = [0i32; 15];
        for k in 0..15 {
            dy_q16[k] = (y_bez[k] as i32) - (y_base[k] as i32);
        }
        let (c0, c1, c2) = fit_basis_coeffs_q16(&dy_q16);
        let span = (t_disp_pq as i64 - tgt_min_pq as i64).max(1);

        primary.trim_offset =
            (L2_TRIM_NEUTRAL as i64 + round_shift_right((c0 as i64) * span * 8, 16))
                .clamp(0, 4095) as u16;
        primary.trim_slope =
            (L2_TRIM_NEUTRAL as i64 + round_shift_right((c1 as i64) * 8192, 16)).clamp(0, 4095)
                as u16;
        primary.trim_power =
            (L2_TRIM_NEUTRAL as i64 + round_shift_right((c2 as i64) * span * 4, 16))
                .clamp(0, 4095) as u16;
    }

    // Second anchor (1000 nits = 3079, or 100 nits = 2081 when T_disp is already 1000 nits)
    // attenuates proportionally toward neutral between T_disp and L1 max_pq so displays
    // like an 867-nit LG OLED (t_max_pq = 3030) interpolate smoothly.
    let secondary = if t_second_pq > t_disp_pq {
        if l1.max_pq <= t_second_pq {
            L2Trim::neutral(t_second_pq)
        } else {
            let num = (l1.max_pq - t_second_pq) as u32;
            let den = (l1.max_pq - t_disp_pq) as u32;
            L2Trim {
                target_max_pq: t_second_pq,
                trim_slope: scale_trim_toward_neutral(primary.trim_slope, num, den),
                trim_offset: scale_trim_toward_neutral(primary.trim_offset, num, den),
                trim_power: scale_trim_toward_neutral(primary.trim_power, num, den),
                trim_chroma_weight: L2_TRIM_NEUTRAL,
                trim_saturation_gain: scale_trim_toward_neutral(
                    primary.trim_saturation_gain,
                    num,
                    den,
                ),
                ms_weight: L2_TRIM_NEUTRAL,
            }
        }
    } else {
        // t_second_pq == 2081 when t_disp_pq == 3079: keep same creative look
        L2Trim {
            target_max_pq: t_second_pq,
            ..primary
        }
    };

    [primary, secondary]
}

/// Packs a complete Dolby Vision Profile 8.1 CMv2.9 RPU (`0x19 .. payload .. CRC32 .. 0x80`)
/// with H.265 `0x00 0x00 0x03` emulation-prevention bytes and **no unsolicited `L254`**.
///
/// The resulting buffer parses cleanly under `crate::rpu::parse_rpu(..., ParseOptions::STRICT)`.
pub fn pack_p81_rpu(
    l1: &L1Summary,
    l2: &[L2Trim],
    mastering: &MasteringContext,
    scene_refresh_flag: u8,
    out: &mut [u8],
) -> Result<usize, Error> {
    if out.len() < 16 {
        return Err(Error::Overflow);
    }

    let mut raw = [0u8; MAX_P81_RPU_BYTES];
    let payload_len = {
        let mut bw = BitWriter::new(&mut raw[..MAX_P81_RPU_BYTES - 5]);

        // rpu_data_header (Profile 8.1, 10-bit BL, 12-bit VDR, disable_residual_flag=1)
        bw.write_u(6, 2)?; // rpu_type = 2
        bw.write_u(11, 18)?; // rpu_format = 18
        bw.write_u(4, 1)?; // vdr_rpu_profile = 1 (Profile 8)
        bw.write_u(4, 0)?; // vdr_rpu_level = 0
        bw.write_bool(true)?; // vdr_seq_info_present_flag
        bw.write_bool(false)?; // chroma_resampling_explicit_filter_flag
        bw.write_u(2, 0)?; // coefficient_data_type = 0 (fixed-point)
        bw.write_ue(23)?; // coefficient_log2_denom = 23
        bw.write_u(2, 1)?; // vdr_rpu_normalized_idc = 1
        bw.write_bool(false)?; // bl_video_full_range_flag = 0 (limited)
        bw.write_ue(2)?; // bl_bit_depth_minus8 = 2 (10-bit)
        bw.write_ue(2)?; // el_bit_depth_minus8 = 2 (10-bit)
        bw.write_ue(4)?; // vdr_bit_depth_minus8 = 4 (12-bit)
        bw.write_bool(false)?; // spatial_resampling_filter_flag
        bw.write_u(3, 0)?; // reserved_zero_3bits
        bw.write_bool(false)?; // el_spatial_resampling_filter_flag
        bw.write_bool(true)?; // disable_residual_flag = 1 (no EL/NLQ)
        bw.write_bool(true)?; // vdr_dm_metadata_present_flag
        bw.write_bool(false)?; // use_prev_vdr_rpu_flag

        // rpu_data_mapping: 10->12-bit identity polynomial across Y/Cb/Cr
        bw.write_ue(0)?; // vdr_rpu_id
        bw.write_ue(0)?; // mapping_color_space = YCbCr
        bw.write_ue(0)?; // mapping_chroma_format_idc = 4:2:0
        for _ in 0..3 {
            bw.write_ue(0)?; // num_pivots_minus2 = 0 -> 2 pivots
            bw.write_u(10, 0)?; // pivot[0] = 0
            bw.write_u(10, 1023)?; // pivot[1] delta = 1023
        }
        bw.write_ue(0)?; // num_x_partitions_minus1 = 0
        bw.write_ue(0)?; // num_y_partitions_minus1 = 0
        for _ in 0..3 {
            bw.write_ue(0)?; // mapping_idc = 0 (polynomial)
            bw.write_ue(0)?; // poly_order_minus1 = 0 (order 1)
            bw.write_bool(false)?; // linear_interp_flag = 0
            bw.write_se(0)?; // c0_int = 0
            bw.write_u(23, 0)?; // c0_frac = 0
            bw.write_se(1)?; // c1_int = 1
            bw.write_u(23, 0)?; // c1_frac = 0
        }

        // vdr_dm_data_payload (BT.2020 limited-range PQ)
        bw.write_ue(0)?; // affected_dm_metadata_id
        bw.write_ue(0)?; // current_dm_metadata_id
        bw.write_ue((scene_refresh_flag & 1) as u32)?;

        for &c in &P81_BT2020_YCC_TO_RGB_Q13 {
            bw.write_u(16, (c as u16) as u32)?;
        }
        for &o in &P81_BT2020_YCC_TO_RGB_OFF {
            bw.write_u(32, o)?;
        }
        for &c in &P81_BT2020_RGB_TO_LMS_Q14 {
            bw.write_u(16, (c as u16) as u32)?;
        }

        bw.write_u(16, 0xffff)?; // signal_eotf = ST 2084 PQ
        bw.write_u(16, 0)?; // signal_eotf_param0
        bw.write_u(16, 0)?; // signal_eotf_param1
        bw.write_u(32, 0)?; // signal_eotf_param2
        bw.write_u(5, 12)?; // signal_bit_depth = 12
        bw.write_u(2, 0)?; // signal_color_space = YCbCr
        bw.write_u(2, 0)?; // signal_chroma_format = 4:2:0
        bw.write_u(2, 0)?; // signal_full_range_flag = limited

        let src_min_pq = mastering.source_min_pq.min(4095);
        let src_max_pq = if mastering.source_max_pq == 0 {
            PQ12_1000_NITS
        } else {
            mastering.source_max_pq.min(4095)
        };
        let src_diag = if mastering.source_diagonal == 0 {
            42
        } else {
            mastering.source_diagonal.min(1023)
        };
        bw.write_u(12, src_min_pq as u32)?;
        bw.write_u(12, src_max_pq as u32)?;
        bw.write_u(10, src_diag as u32)?;

        // CMv2.9 extension blocks: L1 + L2[...] + optional L6 (no unsolicited L254)
        let num_l2 = l2.len().min(8);
        let num_ext = 1 + num_l2 + usize::from(mastering.has_l6);
        bw.write_ue(num_ext as u32)?;
        bw.align_byte_zero()?;

        // L1 block (ext_block_length = 5 bytes = 40 bits: 3x12b + 4b pad)
        bw.write_ue(5)?;
        bw.write_u(8, 1)?;
        bw.write_u(12, (l1.min_pq.min(4095)) as u32)?;
        bw.write_u(12, (l1.max_pq.min(4095)) as u32)?;
        bw.write_u(12, (l1.avg_pq.min(4095)) as u32)?;
        bw.write_u(4, 0)?;

        // L2 blocks (ext_block_length = 11 bytes = 88 bits: 7x12b + 4b pad)
        for trim in l2.iter().take(num_l2) {
            bw.write_ue(11)?;
            bw.write_u(8, 2)?;
            bw.write_u(12, (trim.target_max_pq.min(4095)) as u32)?;
            bw.write_u(12, (trim.trim_slope.min(4095)) as u32)?;
            bw.write_u(12, (trim.trim_offset.min(4095)) as u32)?;
            bw.write_u(12, (trim.trim_power.min(4095)) as u32)?;
            bw.write_u(12, (trim.trim_chroma_weight.min(4095)) as u32)?;
            bw.write_u(12, (trim.trim_saturation_gain.min(4095)) as u32)?;
            bw.write_u(12, (trim.ms_weight.min(4095)) as u32)?;
            bw.write_u(4, 0)?;
        }

        // Optional L6 block (ext_block_length = 8 bytes = 64 bits: 4x16b)
        if mastering.has_l6 {
            bw.write_ue(8)?;
            bw.write_u(8, 6)?;
            bw.write_u(16, mastering.max_display_mastering_lum as u32)?;
            bw.write_u(16, mastering.min_display_mastering_lum as u32)?;
            bw.write_u(16, mastering.max_cll as u32)?;
            bw.write_u(16, mastering.max_fall as u32)?;
        }

        bw.align_byte_zero()?;
        bw.byte_len()
    };

    let crc = crc32_mpeg2(&raw[..payload_len], 0);
    let crc_bytes = crc.to_be_bytes();
    raw[payload_len..payload_len + 4].copy_from_slice(&crc_bytes);
    raw[payload_len + 4] = 0x80;

    out[0] = 0x19;
    let escaped = insert_emulation(&raw[..payload_len + 5], &mut out[1..])?;
    Ok(1 + escaped)
}

/// Stateful HDR10+ -> Dolby Vision Profile 8.1 converter maintaining PTS-ordered
/// shot-boundary detection (`scene_refresh_flag`) and intra-shot EMA smoothing.
#[derive(Clone, Debug)]
pub struct Hdr10PlusConverter {
    initialized: bool,
    prev_l1: L1Summary,
    prev_tone_mapping: bool,
    prev_knee_x: u16,
    prev_knee_y: u16,
    prev_num_anchors: u8,
    prev_anchors: [u16; MAX_BEZIER_ANCHORS],
}

impl Default for Hdr10PlusConverter {
    fn default() -> Self {
        Self::new()
    }
}

impl Hdr10PlusConverter {
    /// Creates a fresh converter instance (next frame will emit `scene_refresh_flag = 1`).
    pub const fn new() -> Self {
        Self {
            initialized: false,
            prev_l1: L1Summary {
                min_pq: 0,
                max_pq: PQ12_1000_NITS,
                avg_pq: 1539,
            },
            prev_tone_mapping: false,
            prev_knee_x: 0,
            prev_knee_y: 0,
            prev_num_anchors: 0,
            prev_anchors: [0; MAX_BEZIER_ANCHORS],
        }
    }

    /// Resets temporal shot-hysteresis state (call on seek or stream restart).
    pub fn reset(&mut self) {
        self.initialized = false;
    }

    fn detect_shot_cut(&self, raw_l1: &L1Summary, meta: &Hdr10PlusMeta) -> bool {
        if !self.initialized {
            return true;
        }
        if raw_l1.avg_pq.abs_diff(self.prev_l1.avg_pq) > 128 {
            return true;
        }
        if raw_l1.max_pq.abs_diff(self.prev_l1.max_pq) > 256 {
            return true;
        }
        if meta.tone_mapping_flag != self.prev_tone_mapping {
            return true;
        }
        if meta.tone_mapping_flag {
            if meta.num_bezier_anchors != self.prev_num_anchors {
                return true;
            }
            if meta.knee_point_x.abs_diff(self.prev_knee_x) > 64
                || meta.knee_point_y.abs_diff(self.prev_knee_y) > 64
            {
                return true;
            }
            let n = (meta.num_bezier_anchors as usize).min(MAX_BEZIER_ANCHORS);
            for i in 0..n {
                if meta.bezier_anchors[i].abs_diff(self.prev_anchors[i]) > 16 {
                    return true;
                }
            }
        }
        false
    }

    /// Converts parsed [`Hdr10PlusMeta`] into a packed Profile 8.1 CMv2.9 RPU.
    pub fn convert_meta(
        &mut self,
        meta: &Hdr10PlusMeta,
        mastering: &MasteringContext,
        out_rpu: &mut [u8],
    ) -> Result<Hdr10PlusConverted, Error> {
        let raw_l1 = compute_l1(meta, mastering);
        let is_cut = self.detect_shot_cut(&raw_l1, meta);

        let l1 = if is_cut {
            raw_l1
        } else {
            // 1/4 integer EMA within a stable shot to prevent OLED brightness pumping
            let ema = |prev: u16, curr: u16| -> u16 {
                (((prev as u32) * 3 + (curr as u32) + 2) >> 2) as u16
            };
            let max_pq = ema(self.prev_l1.max_pq, raw_l1.max_pq).clamp(PQ12_100_NITS, 4095);
            let min_pq = ema(self.prev_l1.min_pq, raw_l1.min_pq).min(max_pq.saturating_sub(2));
            let avg_pq = ema(self.prev_l1.avg_pq, raw_l1.avg_pq)
                .clamp(min_pq.saturating_add(1), max_pq.saturating_sub(1));
            L1Summary {
                min_pq,
                max_pq,
                avg_pq,
            }
        };

        self.initialized = true;
        self.prev_l1 = l1;
        self.prev_tone_mapping = meta.tone_mapping_flag;
        self.prev_knee_x = meta.knee_point_x;
        self.prev_knee_y = meta.knee_point_y;
        self.prev_num_anchors = meta.num_bezier_anchors;
        self.prev_anchors = meta.bezier_anchors;

        let l2 = fit_l2_trims(meta, &l1, mastering.source_min_pq.min(4095));
        let scene_refresh_flag = u8::from(is_cut);
        let rpu_len = pack_p81_rpu(&l1, &l2, mastering, scene_refresh_flag, out_rpu)?;

        Ok(Hdr10PlusConverted {
            scene_refresh_flag,
            l1,
            l2,
            num_l2: 2,
            rpu_len,
        })
    }

    /// Parses a clean (RBSP) ITU-T T.35 ST 2094-40 payload and converts it to a Profile 8.1 RPU.
    pub fn convert_t35(
        &mut self,
        t35: &[u8],
        mastering: &MasteringContext,
        out_rpu: &mut [u8],
    ) -> Result<Hdr10PlusConverted, Error> {
        let meta = parse_t35(t35)?;
        self.convert_meta(&meta, mastering, out_rpu)
    }

    /// Strips H.265 `0x00 0x00 0x03` EPB from an EBSP T.35 payload and converts it to a P8.1 RPU.
    pub fn convert_t35_epb(
        &mut self,
        t35_ebsp: &[u8],
        mastering: &MasteringContext,
        out_rpu: &mut [u8],
    ) -> Result<Hdr10PlusConverted, Error> {
        let meta = parse_t35_epb(t35_ebsp)?;
        self.convert_meta(&meta, mastering, out_rpu)
    }

    /// Parses a 27-byte CTA-861 HDR10+ HDMI VSIF payload and converts it to a Profile 8.1 RPU.
    pub fn convert_vsif27(
        &mut self,
        vsif: &[u8],
        mastering: &MasteringContext,
        out_rpu: &mut [u8],
    ) -> Result<Hdr10PlusConverted, Error> {
        let meta = parse_vsif27(vsif)?;
        self.convert_meta(&meta, mastering, out_rpu)
    }
}
