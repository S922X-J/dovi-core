// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room Dolby Vision RPU parser, MEL detector, and DM byte serializer.

#![forbid(unsafe_code)]

use crate::bitstream::{strip_emulation, BitReader};
use crate::crc32::crc32_mpeg2;
use crate::Error;

pub const MAX_PIVOTS: usize = 9;
pub const MAX_POLY_PIECES: usize = 8;
pub const MAX_POLY_ORDER: u32 = 2;
pub const MAX_MMR_COEFFS: usize = 22;
pub const MAX_EXT_BLOCKS: usize = 64;
pub const MAX_EXT_PAYLOAD: usize = 64;
pub const MAX_CACHE_SLOTS: usize = 16;
pub const MAX_WORK_BYTES: usize = 4096;

/// Parse options matching `DOVI_RPU_OPT_*`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ParseOptions {
    pub verify_crc: bool,
    pub detect_mel: bool,
}

impl ParseOptions {
    pub const STRICT: Self = Self {
        verify_crc: true,
        detect_mel: true,
    };

    pub fn from_bits(bits: u32) -> Self {
        Self {
            verify_crc: (bits & 1) != 0,
            detect_mel: (bits & 2) != 0,
        }
    }
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct RpuHeader {
    pub rpu_nal_prefix: u8,
    pub rpu_type: u8,
    pub rpu_format: u16,
    pub vdr_rpu_profile: u8,
    pub vdr_rpu_level: u8,
    pub vdr_seq_info_present_flag: bool,
    pub chroma_resampling_explicit_filter_flag: bool,
    pub coefficient_data_type: u8,
    pub coefficient_log2_denom: u32,
    pub vdr_rpu_normalized_idc: u8,
    pub bl_video_full_range_flag: bool,
    pub bl_bit_depth_minus8: u8,
    pub el_bit_depth_minus8: u8,
    pub vdr_bit_depth_minus8: u8,
    pub spatial_resampling_filter_flag: bool,
    pub reserved_zero_3bits: u8,
    pub el_spatial_resampling_filter_flag: bool,
    pub disable_residual_flag: bool,
    pub vdr_dm_metadata_present_flag: bool,
    pub use_prev_vdr_rpu_flag: bool,
    pub prev_vdr_rpu_id: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RpuMapping {
    pub vdr_rpu_id: u32,
    pub mapping_color_space: u32,
    pub mapping_chroma_format_idc: u32,
    pub num_pivots: [u32; 3],
    pub pred_pivot_value: [[u32; MAX_PIVOTS]; 3],
    pub mapping_idc: [u32; 3],
    pub poly_order: [[u32; MAX_POLY_PIECES]; 3],
    pub poly_coef_int: [[[i32; 3]; MAX_POLY_PIECES]; 3],
    pub poly_coef: [[[u32; 3]; MAX_POLY_PIECES]; 3],
    pub mmr_order: [u32; 2],
    pub mmr_coef_int: [[i32; MAX_MMR_COEFFS]; 2],
    pub mmr_coef: [[u32; MAX_MMR_COEFFS]; 2],
    pub nlq_method_idc: u32,
    pub nlq_num_pivots: u32,
    pub nlq_pred_pivot_value: [u32; 2],
    pub nlq_offset: [u32; 3],
    pub vdr_in_max_int: [i32; 3],
    pub vdr_in_max: [u32; 3],
    pub linear_deadzone_slope_int: [i32; 3],
    pub linear_deadzone_slope: [u32; 3],
    pub linear_deadzone_threshold_int: [i32; 3],
    pub linear_deadzone_threshold: [u32; 3],
}

impl Default for RpuMapping {
    fn default() -> Self {
        Self {
            vdr_rpu_id: 0,
            mapping_color_space: 0,
            mapping_chroma_format_idc: 0,
            num_pivots: [0; 3],
            pred_pivot_value: [[0; MAX_PIVOTS]; 3],
            mapping_idc: [0; 3],
            poly_order: [[0; MAX_POLY_PIECES]; 3],
            poly_coef_int: [[[0; 3]; MAX_POLY_PIECES]; 3],
            poly_coef: [[[0; 3]; MAX_POLY_PIECES]; 3],
            mmr_order: [0; 2],
            mmr_coef_int: [[0; MAX_MMR_COEFFS]; 2],
            mmr_coef: [[0; MAX_MMR_COEFFS]; 2],
            nlq_method_idc: 0,
            nlq_num_pivots: 0,
            nlq_pred_pivot_value: [0; 2],
            nlq_offset: [0; 3],
            vdr_in_max_int: [0; 3],
            vdr_in_max: [0; 3],
            linear_deadzone_slope_int: [0; 3],
            linear_deadzone_slope: [0; 3],
            linear_deadzone_threshold_int: [0; 3],
            linear_deadzone_threshold: [0; 3],
        }
    }
}

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DmExtBlock {
    pub length: u32,
    pub level: u8,
    pub payload: [u8; MAX_EXT_PAYLOAD],
}

impl Default for DmExtBlock {
    fn default() -> Self {
        Self {
            length: 0,
            level: 0,
            payload: [0; MAX_EXT_PAYLOAD],
        }
    }
}

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DmData {
    pub affected_dm_metadata_id: u32,
    pub current_dm_metadata_id: u32,
    pub scene_refresh_flag: u32,
    pub ycc_to_rgb_coef: [i16; 9],
    pub ycc_to_rgb_offset: [u32; 3],
    pub rgb_to_lms_coef: [i16; 9],
    pub signal_eotf: u16,
    pub signal_eotf_param0: u16,
    pub signal_eotf_param1: u16,
    pub signal_eotf_param2: u32,
    pub signal_bit_depth: u8,
    pub signal_color_space: u8,
    pub signal_chroma_format: u8,
    pub signal_full_range_flag: u8,
    pub source_min_pq: u16,
    pub source_max_pq: u16,
    pub source_diagonal: u16,
    pub num_ext_blocks: u32,
    pub ext_blocks: [DmExtBlock; MAX_EXT_BLOCKS],
}

impl Default for DmData {
    fn default() -> Self {
        Self {
            affected_dm_metadata_id: 0,
            current_dm_metadata_id: 0,
            scene_refresh_flag: 0,
            ycc_to_rgb_coef: [0; 9],
            ycc_to_rgb_offset: [0; 3],
            rgb_to_lms_coef: [0; 9],
            signal_eotf: 0,
            signal_eotf_param0: 0,
            signal_eotf_param1: 0,
            signal_eotf_param2: 0,
            signal_bit_depth: 0,
            signal_color_space: 0,
            signal_chroma_format: 0,
            signal_full_range_flag: 0,
            source_min_pq: 0,
            source_max_pq: 0,
            source_diagonal: 0,
            num_ext_blocks: 0,
            ext_blocks: [DmExtBlock::default(); MAX_EXT_BLOCKS],
        }
    }
}

#[repr(C)]
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct RpuParsed {
    pub header: RpuHeader,
    pub mapping: RpuMapping,
    pub dm: DmData,
    pub has_mapping: bool,
    pub has_dm: bool,
    pub mel_detected: bool,
    pub crc32_stored: u32,
    pub crc32_computed: u32,
    pub crc32_valid: bool,
}

/// Stateful RPU parser caching up to 16 previous RPU mapping slots (`use_prev_vdr_rpu_flag`).
#[derive(Clone, Debug)]
pub struct RpuParser {
    slot_valid: [bool; MAX_CACHE_SLOTS],
    slot_mapping: [RpuMapping; MAX_CACHE_SLOTS],
}

impl Default for RpuParser {
    fn default() -> Self {
        Self::new()
    }
}

impl RpuParser {
    pub fn new() -> Self {
        Self {
            slot_valid: [false; MAX_CACHE_SLOTS],
            slot_mapping: [RpuMapping::default(); MAX_CACHE_SLOTS],
        }
    }

    pub fn reset(&mut self) {
        self.slot_valid = [false; MAX_CACHE_SLOTS];
    }

    pub fn parse(&mut self, buf: &[u8], options: ParseOptions) -> Result<RpuParsed, Error> {
        parse_rpu_inner(Some(self), buf, options)
    }
}

/// Stateless convenience entrypoint when `use_prev_vdr_rpu_flag` caching is not needed.
pub fn parse_rpu(buf: &[u8], options: ParseOptions) -> Result<RpuParsed, Error> {
    parse_rpu_inner(None, buf, options)
}

/// Detects MEL (trivial NLQ residual) using the exact rule verified against `dovi.ko`.
pub fn detect_mel(m: &RpuMapping) -> bool {
    for c in 0..3 {
        if m.nlq_offset[c] != 0
            || m.vdr_in_max_int[c] != 1
            || m.vdr_in_max[c] != 0
            || m.linear_deadzone_slope_int[c] != 0
            || m.linear_deadzone_slope[c] != 0
            || m.linear_deadzone_threshold_int[c] != 0
            || m.linear_deadzone_threshold[c] != 0
        {
            return false;
        }
    }
    true
}

#[inline]
fn put_be16(dst: &mut [u8], off: usize, v: u16) {
    let b = v.to_be_bytes();
    dst[off] = b[0];
    dst[off + 1] = b[1];
}

#[inline]
fn put_be32(dst: &mut [u8], off: usize, v: u32) {
    let b = v.to_be_bytes();
    dst[off..off + 4].copy_from_slice(&b);
}

fn parse_ext_blocks(bs: &mut BitReader<'_>, dm: &mut DmData) -> Result<(), Error> {
    let count = bs.read_ue()?;
    if count > 0 {
        bs.align_byte()?;
    }

    for _ in 0..count {
        let ext_len = bs.read_ue()?;
        let ext_level = bs.read_u(8)? as u8;

        if (ext_len as usize) > bs.bits_left() / 8 {
            return Err(Error::Truncated);
        }
        let ext_bits = (ext_len as usize) * 8;
        let start_pos = bs.bit_pos();

        let mut blk = DmExtBlock {
            length: 0,
            level: ext_level,
            payload: [0; MAX_EXT_PAYLOAD],
        };

        match ext_level {
            1 => {
                if ext_len >= 5 {
                    let min_pq = bs.read_u(12)? as u16;
                    let max_pq = bs.read_u(12)? as u16;
                    let avg_pq = bs.read_u(12)? as u16;
                    put_be16(&mut blk.payload, 0, min_pq);
                    put_be16(&mut blk.payload, 2, max_pq);
                    put_be16(&mut blk.payload, 4, avg_pq);
                    blk.length = 6;
                }
            }
            2 => {
                if ext_len >= 11 {
                    for k in 0..7 {
                        let v = bs.read_u(12)? as u16;
                        put_be16(&mut blk.payload, k * 2, v);
                    }
                    blk.length = 14;
                }
            }
            3 => {
                if ext_len >= 5 {
                    for k in 0..3 {
                        let v = bs.read_u(12)? as u16;
                        put_be16(&mut blk.payload, k * 2, v);
                    }
                    blk.length = 6;
                }
            }
            4 => {
                if ext_len >= 3 {
                    let a_pq = bs.read_u(12)? as u16;
                    let a_pw = bs.read_u(12)? as u16;
                    put_be16(&mut blk.payload, 0, a_pq);
                    put_be16(&mut blk.payload, 2, a_pw);
                    blk.length = 4;
                }
            }
            5 => {
                if ext_len >= 7 {
                    for k in 0..4 {
                        let v = bs.read_u(13)? as u16;
                        put_be16(&mut blk.payload, k * 2, v);
                    }
                    blk.length = 8;
                }
            }
            6 => {
                if ext_len >= 8 {
                    for k in 0..4 {
                        let v = bs.read_u(16)? as u16;
                        put_be16(&mut blk.payload, k * 2, v);
                    }
                    blk.length = 8;
                }
            }
            8 => {
                if ext_len >= 10 {
                    blk.payload[0] = bs.read_u(8)? as u8;
                    for k in 0..6 {
                        let v = bs.read_u(12)? as u16;
                        put_be16(&mut blk.payload, 1 + k * 2, v);
                    }
                    blk.length = 13;
                    if ext_len >= 12 {
                        let v = bs.read_u(12)? as u16;
                        put_be16(&mut blk.payload, 13, v);
                        blk.length = 15;
                    }
                    if ext_len >= 13 {
                        let v = bs.read_u(12)? as u16;
                        put_be16(&mut blk.payload, 15, v);
                        blk.length = 17;
                    }
                    if ext_len >= 19 {
                        for k in 0..6 {
                            blk.payload[17 + k] = bs.read_u(8)? as u8;
                        }
                        blk.length = 23;
                    }
                    if ext_len >= 25 {
                        for k in 0..6 {
                            blk.payload[23 + k] = bs.read_u(8)? as u8;
                        }
                        blk.length = 29;
                    }
                }
            }
            9 => {
                if ext_len >= 1 {
                    blk.payload[0] = bs.read_u(8)? as u8;
                    blk.length = 1;
                    if ext_len >= 17 {
                        for k in 0..8 {
                            let v = bs.read_u(16)? as u16;
                            put_be16(&mut blk.payload, 1 + k * 2, v);
                        }
                        blk.length = 17;
                    }
                }
            }
            11 => {
                if ext_len >= 4 {
                    for k in 0..4 {
                        blk.payload[k] = bs.read_u(8)? as u8;
                    }
                    blk.length = 4;
                }
            }
            254 => {
                if ext_len >= 2 {
                    blk.payload[0] = bs.read_u(8)? as u8;
                    blk.payload[1] = bs.read_u(8)? as u8;
                    blk.length = 2;
                }
            }
            255 => {
                if ext_len >= 6 {
                    for k in 0..6 {
                        blk.payload[k] = bs.read_u(8)? as u8;
                    }
                    blk.length = 6;
                }
            }
            _ => {
                if (ext_len as usize) <= MAX_EXT_PAYLOAD {
                    for b in 0..(ext_len as usize) {
                        blk.payload[b] = bs.read_u(8)? as u8;
                    }
                    blk.length = ext_len;
                }
            }
        }

        let consumed = bs.bit_pos() - start_pos;
        if consumed > ext_bits {
            return Err(Error::OutOfRange);
        }
        bs.skip(ext_bits - consumed)?;

        let n = dm.num_ext_blocks as usize;
        if blk.length > 0 && n < MAX_EXT_BLOCKS {
            dm.ext_blocks[n] = blk;
            dm.num_ext_blocks = (n + 1) as u32;
        }
    }

    Ok(())
}

fn parse_rpu_inner(
    mut ctx: Option<&mut RpuParser>,
    buf: &[u8],
    options: ParseOptions,
) -> Result<RpuParsed, Error> {
    if buf.len() < 6 {
        return Err(Error::InvalidArgs);
    }

    let mut out = RpuParsed::default();

    // 1. Strip optional Annex-B start code and HEVC UNSPEC62 NAL header
    let mut off = 0usize;
    if buf.len() >= 4 && buf[0] == 0 && buf[1] == 0 && buf[2] == 0 && buf[3] == 1 {
        off = 4;
    } else if buf.len() >= 3 && buf[0] == 0 && buf[1] == 0 && buf[2] == 1 {
        off = 3;
    }
    if off + 2 < buf.len() && buf[off] == 0x7c && buf[off + 1] == 0x01 {
        off += 2;
    }
    if off >= buf.len() || buf[off] != 0x19 {
        return Err(Error::Framing);
    }
    out.header.rpu_nal_prefix = buf[off];
    off += 1;

    // 2. Remove HEVC 0x00 0x00 0x03 emulation prevention bytes
    let mut work = [0u8; MAX_WORK_BYTES];
    let mut wlen = strip_emulation(&buf[off..], &mut work)?;

    // 3. Trim trailing zero bytes and verify 0x80 RBSP stop byte
    while wlen > 0 && work[wlen - 1] == 0x00 {
        wlen -= 1;
    }
    if wlen < 5 {
        return Err(Error::Truncated);
    }
    if work[wlen - 1] != 0x80 {
        return Err(Error::Framing);
    }
    wlen -= 1;
    if wlen < 5 {
        return Err(Error::Truncated);
    }

    // 4. Verify trailing 32-bit MPEG-2 CRC
    let payload_bytes = wlen - 4;
    let stored_crc = u32::from_be_bytes([
        work[payload_bytes],
        work[payload_bytes + 1],
        work[payload_bytes + 2],
        work[payload_bytes + 3],
    ]);
    let computed_crc = crc32_mpeg2(&work[..payload_bytes], 0);
    out.crc32_stored = stored_crc;
    out.crc32_computed = computed_crc;
    out.crc32_valid = stored_crc == computed_crc;

    if options.verify_crc && !out.crc32_valid {
        return Err(Error::BadCrc);
    }

    // 5. Parse rpu_data_header
    let mut bs = BitReader::new(&work[..payload_bytes], payload_bytes * 8);
    out.header.rpu_type = bs.read_u(6)? as u8;
    out.header.rpu_format = bs.read_u(11)? as u16;
    if out.header.rpu_type != 2 {
        return Err(Error::OutOfRange);
    }

    out.header.vdr_rpu_profile = bs.read_u(4)? as u8;
    out.header.vdr_rpu_level = bs.read_u(4)? as u8;
    out.header.vdr_seq_info_present_flag = bs.read_bool()?;

    if out.header.vdr_seq_info_present_flag {
        out.header.chroma_resampling_explicit_filter_flag = bs.read_bool()?;
        out.header.coefficient_data_type = bs.read_u(2)? as u8;
        if out.header.coefficient_data_type == 0 {
            out.header.coefficient_log2_denom = bs.read_ue()?;
            if out.header.coefficient_log2_denom > 23 {
                return Err(Error::OutOfRange);
            }
        } else {
            return Err(Error::OutOfRange);
        }

        out.header.vdr_rpu_normalized_idc = bs.read_u(2)? as u8;
        out.header.bl_video_full_range_flag = bs.read_bool()?;

        if (out.header.rpu_format & 0x700) == 0 {
            let bl_m8 = bs.read_ue()?;
            let el_m8 = bs.read_ue()?;
            let vdr_m8 = bs.read_ue()?;
            if bl_m8 > 8 || el_m8 > 8 || vdr_m8 > 8 {
                return Err(Error::OutOfRange);
            }
            out.header.bl_bit_depth_minus8 = bl_m8 as u8;
            out.header.el_bit_depth_minus8 = el_m8 as u8;
            out.header.vdr_bit_depth_minus8 = vdr_m8 as u8;
            out.header.spatial_resampling_filter_flag = bs.read_bool()?;
            out.header.reserved_zero_3bits = bs.read_u(3)? as u8;
            out.header.el_spatial_resampling_filter_flag = bs.read_bool()?;
            out.header.disable_residual_flag = bs.read_bool()?;
        }
    }

    out.header.vdr_dm_metadata_present_flag = bs.read_bool()?;
    out.header.use_prev_vdr_rpu_flag = bs.read_bool()?;

    let bl_bits = (out.header.bl_bit_depth_minus8 as u32) + 8;
    let el_bits = (out.header.el_bit_depth_minus8 as u32) + 8;
    let coef_bits = out.header.coefficient_log2_denom;

    // 6. Parse or restore rpu_data_mapping + rpu_data_nlq
    if out.header.use_prev_vdr_rpu_flag {
        out.header.prev_vdr_rpu_id = bs.read_ue()?;
        let id = out.header.prev_vdr_rpu_id as usize;
        match ctx.as_deref() {
            Some(c) if id < MAX_CACHE_SLOTS && c.slot_valid[id] => {
                out.mapping = c.slot_mapping[id];
                out.has_mapping = true;
            }
            _ => return Err(Error::NoPrevRpu),
        }
    } else {
        let m = &mut out.mapping;
        m.vdr_rpu_id = bs.read_ue()?;
        m.mapping_color_space = bs.read_ue()?;
        m.mapping_chroma_format_idc = bs.read_ue()?;

        for cmp in 0..3 {
            let np = bs.read_ue()?.checked_add(2).ok_or(Error::OutOfRange)?;
            if (np as usize) > MAX_PIVOTS {
                return Err(Error::OutOfRange);
            }
            m.num_pivots[cmp] = np;

            let mut acc = 0u32;
            for p in 0..(np as usize) {
                let delta = bs.read_u(bl_bits)?;
                acc = acc.wrapping_add(delta);
                m.pred_pivot_value[cmp][p] = acc;
            }
        }

        if (out.header.rpu_format & 0x700) == 0 && !out.header.disable_residual_flag {
            m.nlq_method_idc = bs.read_u(3)?;
            m.nlq_num_pivots = 2;
            let p0 = bs.read_u(bl_bits)?;
            let p1 = bs.read_u(bl_bits)?;
            m.nlq_pred_pivot_value[0] = p0;
            m.nlq_pred_pivot_value[1] = p0.wrapping_add(p1);
        }

        let num_x_part = bs.read_ue()?.checked_add(1).ok_or(Error::OutOfRange)?;
        let num_y_part = bs.read_ue()?.checked_add(1).ok_or(Error::OutOfRange)?;
        if num_x_part > 1 || num_y_part > 1 {
            let _ = bs.read_u(1)?;
        }
        if num_x_part != 1 || num_y_part != 1 {
            return Err(Error::OutOfRange);
        }

        for cmp in 0..3 {
            let pieces = (m.num_pivots[cmp] - 1) as usize;
            for pi in 0..pieces {
                let midc = bs.read_ue()?;
                if pi == 0 {
                    m.mapping_idc[cmp] = midc;
                }
                if midc == 0 {
                    let order = bs.read_ue()?.checked_add(1).ok_or(Error::OutOfRange)?;
                    if order > MAX_POLY_ORDER {
                        return Err(Error::OutOfRange);
                    }
                    m.poly_order[cmp][pi] = order;

                    let linear_interp = if order == 1 { bs.read_bool()? } else { false };
                    if linear_interp {
                        m.poly_coef_int[cmp][pi][0] = bs.read_se()?;
                        m.poly_coef[cmp][pi][0] = bs.read_u(coef_bits)?;
                        m.poly_coef_int[cmp][pi][1] = bs.read_se()?;
                        m.poly_coef[cmp][pi][1] = bs.read_u(coef_bits)?;
                    } else {
                        for k in 0..=(order as usize) {
                            m.poly_coef_int[cmp][pi][k] = bs.read_se()?;
                            m.poly_coef[cmp][pi][k] = bs.read_u(coef_bits)?;
                        }
                    }
                } else if midc == 1 {
                    if cmp == 0 {
                        return Err(Error::OutOfRange);
                    }
                    let mmr_ord = bs.read_u(2)? + 1;
                    if mmr_ord > 3 {
                        return Err(Error::OutOfRange);
                    }
                    m.mmr_order[cmp - 1] = mmr_ord;
                    m.mmr_coef_int[cmp - 1][0] = bs.read_se()?;
                    m.mmr_coef[cmp - 1][0] = bs.read_u(coef_bits)?;
                    let mut idx = 1usize;
                    for _ord in 1..=mmr_ord {
                        for _j in 0..7 {
                            m.mmr_coef_int[cmp - 1][idx] = bs.read_se()?;
                            m.mmr_coef[cmp - 1][idx] = bs.read_u(coef_bits)?;
                            idx += 1;
                        }
                    }
                } else {
                    return Err(Error::OutOfRange);
                }
            }
        }

        if !out.header.disable_residual_flag {
            for cmp in 0..3 {
                m.nlq_offset[cmp] = bs.read_u(el_bits)?;
                m.vdr_in_max_int[cmp] = bs.read_se()?;
                m.vdr_in_max[cmp] = bs.read_u(coef_bits)?;
                if m.nlq_method_idc == 0 {
                    m.linear_deadzone_slope_int[cmp] = bs.read_se()?;
                    m.linear_deadzone_slope[cmp] = bs.read_u(coef_bits)?;
                    m.linear_deadzone_threshold_int[cmp] = bs.read_se()?;
                    m.linear_deadzone_threshold[cmp] = bs.read_u(coef_bits)?;
                }
            }
        }

        out.has_mapping = true;
        if let Some(c) = ctx.as_deref_mut() {
            let id = m.vdr_rpu_id as usize;
            if id < MAX_CACHE_SLOTS {
                c.slot_mapping[id] = *m;
                c.slot_valid[id] = true;
            }
        }
    }

    // 7. MEL auto-detection
    if !out.header.disable_residual_flag && out.has_mapping && detect_mel(&out.mapping) {
        out.mel_detected = true;
        if options.detect_mel {
            out.header.disable_residual_flag = true;
        }
    }

    // 8. Parse vdr_dm_data_payload
    if out.header.vdr_dm_metadata_present_flag {
        let dm = &mut out.dm;
        dm.affected_dm_metadata_id = bs.read_ue()?;
        dm.current_dm_metadata_id = bs.read_ue()?;
        dm.scene_refresh_flag = bs.read_ue()?;

        for i in 0..9 {
            dm.ycc_to_rgb_coef[i] = bs.read_u(16)? as i16;
        }
        for i in 0..3 {
            dm.ycc_to_rgb_offset[i] = bs.read_u(32)?;
        }
        for i in 0..9 {
            dm.rgb_to_lms_coef[i] = bs.read_u(16)? as i16;
        }

        dm.signal_eotf = bs.read_u(16)? as u16;
        dm.signal_eotf_param0 = bs.read_u(16)? as u16;
        dm.signal_eotf_param1 = bs.read_u(16)? as u16;
        dm.signal_eotf_param2 = bs.read_u(32)?;

        dm.signal_bit_depth = bs.read_u(5)? as u8;
        dm.signal_color_space = bs.read_u(2)? as u8;
        dm.signal_chroma_format = bs.read_u(2)? as u8;
        dm.signal_full_range_flag = bs.read_u(2)? as u8;

        dm.source_min_pq = bs.read_u(12)? as u16;
        dm.source_max_pq = bs.read_u(12)? as u16;
        dm.source_diagonal = bs.read_u(10)? as u16;

        // CMv2.9 extension blocks
        parse_ext_blocks(&mut bs, dm)?;

        // Optional CMv4.0 extension blocks
        if bs.bits_left() >= 8 && bs.has_nonzero_remaining() {
            parse_ext_blocks(&mut bs, dm)?;
        }

        out.has_dm = true;
    }

    Ok(out)
}

/// Serializes `DmData` into the exact 71-byte big-endian fixed header + TLV blocks.
pub fn dm_to_bytes(dm: &DmData, out: &mut [u8]) -> Result<usize, Error> {
    if out.len() < 71 {
        return Err(Error::Overflow);
    }

    let mut pos = 0usize;
    out[pos] = (((dm.affected_dm_metadata_id & 0x0f) << 4) | (dm.current_dm_metadata_id & 0x0f)) as u8;
    pos += 1;
    out[pos] = (dm.scene_refresh_flag & 0xff) as u8;
    pos += 1;

    for &c in &dm.ycc_to_rgb_coef {
        put_be16(out, pos, c as u16);
        pos += 2;
    }
    for &o in &dm.ycc_to_rgb_offset {
        put_be32(out, pos, o);
        pos += 4;
    }
    for &c in &dm.rgb_to_lms_coef {
        put_be16(out, pos, c as u16);
        pos += 2;
    }

    put_be16(out, pos, dm.signal_eotf);
    pos += 2;
    put_be16(out, pos, dm.signal_eotf_param0);
    pos += 2;
    put_be16(out, pos, dm.signal_eotf_param1);
    pos += 2;
    put_be32(out, pos, dm.signal_eotf_param2);
    pos += 4;

    out[pos] = dm.signal_bit_depth;
    pos += 1;
    out[pos] = dm.signal_color_space;
    pos += 1;
    out[pos] = dm.signal_chroma_format;
    pos += 1;
    out[pos] = dm.signal_full_range_flag;
    pos += 1;

    put_be16(out, pos, dm.source_min_pq);
    pos += 2;
    put_be16(out, pos, dm.source_max_pq);
    pos += 2;
    put_be16(out, pos, dm.source_diagonal);
    pos += 2;

    let nblk = (dm.num_ext_blocks as usize).min(MAX_EXT_BLOCKS);
    out[pos] = (nblk & 0xff) as u8;
    pos += 1; // pos == 71

    for i in 0..nblk {
        let blk = &dm.ext_blocks[i];
        let blen = blk.length as usize;
        if blen > MAX_EXT_PAYLOAD {
            return Err(Error::OutOfRange);
        }
        if pos + 5 + blen > out.len() {
            return Err(Error::Overflow);
        }
        put_be32(out, pos, blk.length);
        pos += 4;
        out[pos] = blk.level;
        pos += 1;
        if blen > 0 {
            out[pos..pos + blen].copy_from_slice(&blk.payload[..blen]);
            pos += blen;
        }
    }

    Ok(pos)
}
