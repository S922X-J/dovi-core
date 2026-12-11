// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! SMPTE ST 2084 Q18 conversions, BT.1886/HLG gamma-to-linear LUTs,
//! DMv2.9/4.0 trim extraction, and Hermite + creative-trim TM-LUT synthesis.

#![forbid(unsafe_code)]

use crate::rpu::DmData;

/// 65-point SMPTE ST 2084 EOTF anchor table in Q18 (`10000 * 2^18 = 0x9c400000`).
const ST2084_Q18_ANCHORS: [u32; 65] = [
    0, 1404, 5644, 13598, 26377,
    45295, 71896, 107989, 155685, 217445,
    296130, 395060, 518083, 669650, 854906,
    1079786, 1351136, 1676840, 2065973, 2528971,
    3077834, 3726344, 4490334, 5387978, 6440135,
    7670742, 9107266, 10781216, 12728746, 14991336,
    17616586, 20659123, 24181659, 28256200, 32965452,
    38404449, 44682429, 51925020, 60276768, 69904081,
    80998645, 93781409, 108507220, 125470247, 145010299,
    167520237, 193454641, 223339989, 257786605, 297502725,
    343311065, 396168374, 457188546, 527669978, 609128031,
    703333575, 812358882, 938632343, 1085003850, 1254823060,
    1452033292, 1681284410, 1948068827, 2258885751, 2621440000,
];

/// 33-point ITU-R BT.1886 (`0.005..100` nits, gamma 2.4) Q18 anchors.
const BT1886_Q18_ANCHORS: [u32; 33] = [
    1311, 16945, 56837, 126587, 230512, 372228,
    554888, 781320, 1054097, 1375596, 1748028, 2173471,
    2653888, 3191139, 3787000, 4443167, 5161269, 5942872,
    6789487, 7702574, 8683546, 9733773, 10854586, 12047278,
    13313111, 14653312, 16069079, 17561585, 19131972, 20781362,
    22510851, 24321512, 26214400,
];

/// 33-point ITU-R BT.2100 HLG (`0..1000` nits, system gamma 1.2) Q18 anchors.
const HLG_1000_Q18_ANCHORS: [u32; 33] = [
    0, 17125, 90387, 239180, 477066, 815009,
    1262401, 1827552, 2517969, 3340539, 4301644, 5407256,
    6662995, 8074182, 9645878, 11382915, 13289922, 15496920,
    18195118, 21497451, 25543196, 30504126, 36592085, 44068342,
    53255116, 64549793, 78442460, 95537529, 116580401, 142490359,
    174401126, 213710893, 262144000,
];

/// Converts 12-bit SMPTE ST 2084 PQ code `[0..4095]` to Q18 luminance (`cd/m^2 * 2^18`).
#[inline]
pub fn pq12_to_l(pq12: u16) -> u32 {
    if pq12 >= 4095 {
        return ST2084_Q18_ANCHORS[64];
    }
    let idx = (pq12 >> 6) as usize;
    let frac = (pq12 & 63) as u64;
    let a = ST2084_Q18_ANCHORS[idx];
    let b = ST2084_Q18_ANCHORS[idx + 1];
    let span = if idx == 63 { 63u64 } else { 64u64 };
    a + ((((b - a) as u64) * frac) / span) as u32
}

/// Converts Q18 luminance (`cd/m^2 * 2^18`) to 12-bit SMPTE ST 2084 PQ code `[0..4095]`.
#[inline]
pub fn l_to_pq12(lum_q18: u32) -> u16 {
    if lum_q18 == 0 {
        return 0;
    }
    if lum_q18 >= ST2084_Q18_ANCHORS[64] {
        return 4095;
    }
    let mut lo = 0usize;
    let mut hi = 64usize;
    while lo + 1 < hi {
        let mid = (lo + hi) >> 1;
        if ST2084_Q18_ANCHORS[mid] <= lum_q18 {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let a = ST2084_Q18_ANCHORS[lo];
    let b = ST2084_Q18_ANCHORS[lo + 1];
    let span = if lo == 63 { 63u64 } else { 64u64 };
    let frac = if b > a {
        ((((lum_q18 - a) as u64) * span + ((b - a) as u64) / 2) / ((b - a) as u64)) as u32
    } else {
        0
    };
    let pq = ((lo as u32) << 6) + frac;
    pq.min(4095) as u16
}

/// Hardware DM LUT set matching `struct dovi_dm_lut_ipcore`.
#[repr(C)]
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DmLut {
    pub tm_lut_i: [u32; 256],
    pub tm_lut_s: [u32; 256],
    pub sm_lut_i: [u32; 256],
    pub sm_lut_s: [u32; 256],
    pub g_2_l: [u32; 256],
}

impl Default for DmLut {
    fn default() -> Self {
        Self {
            tm_lut_i: [0; 256],
            tm_lut_s: [0; 256],
            sm_lut_i: [0; 256],
            sm_lut_s: [0; 256],
            g_2_l: [0; 256],
        }
    }
}

/// Gamma-to-linear LUT presets.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum G2lMode {
    None = 0,
    SdrBt1886 = 1,
    Hlg1000 = 2,
}

/// Extracted DMv2.9 / DMv4.0 dynamic trim parameters (12-bit neutral = 2048).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TrimParams {
    pub src_min_pq: u16,
    pub src_max_pq: u16,
    pub src_avg_pq: u16,
    pub trim_slope: u16,
    pub trim_offset: u16,
    pub trim_power: u16,
    pub trim_chroma_wt: u16,
    pub trim_sat_gain: u16,
    pub has_trim: bool,
}

impl Default for TrimParams {
    fn default() -> Self {
        Self {
            src_min_pq: 0,
            src_max_pq: 3079,
            src_avg_pq: 1539,
            trim_slope: 2048,
            trim_offset: 2048,
            trim_power: 2048,
            trim_chroma_wt: 2048,
            trim_sat_gain: 2048,
            has_trim: false,
        }
    }
}

#[inline]
fn pack_lut_pair(a: u16, b: u16) -> u32 {
    ((a & 0x7fff) as u32) | (((b & 0x7fff) as u32) << 15)
}

#[inline]
fn get_be16(p: &[u8], off: usize) -> u16 {
    u16::from_be_bytes([p[off], p[off + 1]])
}

#[inline]
fn clamp_pq12(v: i32) -> u16 {
    v.clamp(0, 4095) as u16
}

#[inline]
fn l8_target_idx_to_pq(idx: u8) -> u16 {
    match idx {
        1 => 2081,
        18 => 2851,
        27 => 3079,
        37 => 3388,
        48 => 3696,
        _ => 3079,
    }
}

/// Fills the exact identity/bypass DM LUT matching `dovi_fill_identity_lut`.
pub fn fill_identity_lut(lut: &mut DmLut) {
    for i in 0..256u32 {
        let i0 = 2 * i;
        let i1 = 2 * i + 1;

        let t0 = i0.wrapping_mul(0x0008_0400).wrapping_add(0x2000);
        let e0 = if (t0 & 0xffff_0000) < 0x1000_0000 {
            (t0 >> 16) as u16
        } else {
            0x0fff
        };
        let t1 = i1.wrapping_mul(0x0008_0400).wrapping_add(0x2000);
        let e1 = if (t1 & 0xffff_0000) < 0x1000_0000 {
            (t1 >> 16) as u16
        } else {
            0x0fff
        };

        let idx = i as usize;
        lut.tm_lut_i[idx] = pack_lut_pair(e0, e1);
        lut.tm_lut_s[idx] = 0x0800_1000;
        lut.sm_lut_i[idx] = 0x0800_1000;
        lut.sm_lut_s[idx] = 0x0800_1000;
        lut.g_2_l[idx] = 0;
    }
}

/// Fills a 256-entry gamma-to-linear LUT in Q18 nits.
pub fn fill_g2l_lut(mode: G2lMode, g_2_l: &mut [u32; 256]) {
    let anchors = match mode {
        G2lMode::SdrBt1886 => &BT1886_Q18_ANCHORS,
        G2lMode::Hlg1000 => &HLG_1000_Q18_ANCHORS,
        G2lMode::None => {
            *g_2_l = [0; 256];
            return;
        }
    };

    for i in 0..256u32 {
        let scaled = i * 32;
        let idx = (scaled / 255) as usize;
        let rem = (scaled % 255) as u64;
        if idx >= 32 {
            g_2_l[i as usize] = anchors[32];
        } else {
            let a = anchors[idx];
            let b = anchors[idx + 1];
            g_2_l[i as usize] = a + ((((b - a) as u64) * rem + 127) / 255) as u32;
        }
    }
}

/// Extracts L1 + L3 offset + closest L2/L8 creative trim for `target_max_pq`.
pub fn extract_trim_params(dm: Option<&DmData>, target_max_pq: u16) -> TrimParams {
    let mut out = TrimParams::default();
    let Some(dm) = dm else {
        return out;
    };

    out.src_min_pq = dm.source_min_pq;
    out.src_max_pq = dm.source_max_pq;
    out.src_avg_pq = ((out.src_min_pq as u32 + out.src_max_pq as u32) / 2) as u16;

    let nblk = (dm.num_ext_blocks as usize).min(dm.ext_blocks.len());
    let mut l3_min_off = 0i32;
    let mut l3_max_off = 0i32;
    let mut l3_avg_off = 0i32;

    for i in 0..nblk {
        let blk = &dm.ext_blocks[i];
        if blk.level == 1 && blk.length >= 6 {
            out.src_min_pq = get_be16(&blk.payload, 0);
            out.src_max_pq = get_be16(&blk.payload, 2);
            out.src_avg_pq = get_be16(&blk.payload, 4);
        } else if blk.level == 3 && blk.length >= 6 {
            l3_min_off = get_be16(&blk.payload, 0) as i32 - 2048;
            l3_max_off = get_be16(&blk.payload, 2) as i32 - 2048;
            l3_avg_off = get_be16(&blk.payload, 4) as i32 - 2048;
        }
    }

    out.src_min_pq = clamp_pq12(out.src_min_pq as i32 + l3_min_off);
    out.src_max_pq = clamp_pq12(out.src_max_pq as i32 + l3_max_off);
    out.src_avg_pq = clamp_pq12(out.src_avg_pq as i32 + l3_avg_off);

    let mut best_dist = u32::MAX;
    for i in 0..nblk {
        let blk = &dm.ext_blocks[i];
        if blk.level == 2 && blk.length >= 14 {
            let tpq = get_be16(&blk.payload, 0);
            let dist = tpq.abs_diff(target_max_pq) as u32;
            if dist < best_dist {
                best_dist = dist;
                out.trim_slope = get_be16(&blk.payload, 2);
                out.trim_offset = get_be16(&blk.payload, 4);
                out.trim_power = get_be16(&blk.payload, 6);
                out.trim_chroma_wt = get_be16(&blk.payload, 8);
                out.trim_sat_gain = get_be16(&blk.payload, 10);
                out.has_trim = true;
            }
        } else if blk.level == 8 && blk.length >= 13 {
            let tpq = l8_target_idx_to_pq(blk.payload[0]);
            let dist = tpq.abs_diff(target_max_pq) as u32;
            if dist <= best_dist {
                best_dist = dist;
                out.trim_slope = get_be16(&blk.payload, 1);
                out.trim_offset = get_be16(&blk.payload, 3);
                out.trim_power = get_be16(&blk.payload, 5);
                out.trim_chroma_wt = get_be16(&blk.payload, 7);
                out.trim_sat_gain = get_be16(&blk.payload, 9);
                out.has_trim = true;
            }
        }
    }

    out
}

/// Fills clean-room Hermite tone-mapping DM LUT bit-exact with `dovi_fill_tm_lut`.
pub fn fill_tm_lut(
    src_min_pq: u16,
    src_max_pq: u16,
    tgt_min_pq: u16,
    tgt_max_pq: u16,
    lut: &mut DmLut,
) {
    if src_max_pq <= src_min_pq || tgt_max_pq <= tgt_min_pq {
        fill_identity_lut(lut);
        return;
    }
    if src_max_pq <= tgt_max_pq && src_min_pq >= tgt_min_pq {
        fill_identity_lut(lut);
        return;
    }

    let s_min = src_min_pq as u32;
    let s_max = src_max_pq as u32;
    let t_min = tgt_min_pq as u32;
    let t_max = tgt_max_pq as u32;

    let mut knee = t_min + ((t_max - t_min) * 3) / 4;
    if knee < s_min {
        knee = s_min;
    }

    let mut tm_i = [0u16; 512];
    let mut tm_s = [0u16; 512];

    for i in 0..512u32 {
        let x = (i * 4095 + 255) / 511;
        let y = if x <= t_min {
            t_min
        } else if x <= knee || s_max <= knee {
            x.min(t_max)
        } else if x >= s_max {
            t_max
        } else {
            let dx = (s_max - knee) as u64;
            let u_q12 = (((x - knee) as u64) << 12) / dx;
            let u2 = (u_q12 * u_q12) >> 12;
            let u3 = (u2 * u_q12) >> 12;

            let h00 = (2 * u3) as i64 - (3 * u2) as i64 + 4096;
            let h10 = (u3 as i64) - (2 * u2) as i64 + (u_q12 as i64);
            let h01 = (3 * u2) as i64 - (2 * u3) as i64;

            let val = (h00 * (knee as i64) + h10 * (dx as i64) + h01 * (t_max as i64) + 2048) >> 12;
            val.clamp(t_min as i64, t_max as i64) as u32
        };

        let idx = i as usize;
        tm_i[idx] = (y & 0x0fff) as u16;
        if x > 0 && y < x {
            let gain = (((y as u64) << 12) / (x as u64)) as u32;
            tm_s[idx] = gain.min(0x1000) as u16;
        } else {
            tm_s[idx] = 0x1000;
        }
    }

    for i in 0..256usize {
        lut.tm_lut_i[i] = pack_lut_pair(tm_i[2 * i], tm_i[2 * i + 1]);
        lut.tm_lut_s[i] = pack_lut_pair(tm_s[2 * i], tm_s[2 * i + 1]);
        lut.sm_lut_i[i] = 0x0800_1000;
        lut.sm_lut_s[i] = 0x0800_1000;
        lut.g_2_l[i] = 0;
    }
}

/// Fills trim-aware DM LUT bit-exact with `dovi_fill_tm_lut_ext`.
pub fn fill_tm_lut_ext(
    trim: &TrimParams,
    tgt_min_pq: u16,
    tgt_max_pq: u16,
    lut: &mut DmLut,
) {
    if trim.src_max_pq <= trim.src_min_pq || tgt_max_pq <= tgt_min_pq {
        fill_identity_lut(lut);
        return;
    }

    fill_tm_lut(trim.src_min_pq, trim.src_max_pq, tgt_min_pq, tgt_max_pq, lut);
    if !trim.has_trim {
        return;
    }

    let slope_delta = trim.trim_slope as i32 - 2048;
    let off_pq = (trim.trim_offset as i32 - 2048) / 8;
    let power_delta = trim.trim_power as i32 - 2048;
    let sat_delta = trim.trim_sat_gain as i32 - 2048;

    let slope_q12 = 4096 + (slope_delta / 2);
    let sat_q12 = (4096 + (sat_delta / 2)).clamp(1024, 6144);

    let mid = (tgt_min_pq as i32 + tgt_max_pq as i32) / 2;
    let span = (tgt_max_pq as i32 - tgt_min_pq as i32).max(1);

    for i in 0..256usize {
        let mut y_pair = [
            (lut.tm_lut_i[i] & 0x7fff) as u16,
            ((lut.tm_lut_i[i] >> 15) & 0x7fff) as u16,
        ];
        let mut s_pair = [
            (lut.tm_lut_s[i] & 0x7fff) as u16,
            ((lut.tm_lut_s[i] >> 15) & 0x7fff) as u16,
        ];

        for k in 0..2 {
            let y = y_pair[k] as i32;
            let mut adj = mid + ((((y - mid) as i64) * (slope_q12 as i64)) >> 12) as i32 + off_pq;
            if power_delta != 0 && y > tgt_min_pq as i32 && y < tgt_max_pq as i32 {
                let u_q10 = (((y - tgt_min_pq as i32) as i64) << 10) / (span as i64);
                let bow_q10 = (u_q10 * (1024 - u_q10)) >> 10;
                adj += ((bow_q10 * (power_delta as i64)) >> 12) as i32;
            }
            adj = adj.clamp(tgt_min_pq as i32, tgt_max_pq as i32);
            y_pair[k] = adj as u16;

            let sc = ((((s_pair[k] as u64) * (sat_q12 as u64)) >> 12) as u32).min(0x1fff);
            s_pair[k] = sc as u16;
        }

        lut.tm_lut_i[i] = pack_lut_pair(y_pair[0], y_pair[1]);
        lut.tm_lut_s[i] = pack_lut_pair(s_pair[0], s_pair[1]);
    }
}
