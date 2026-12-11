// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room Core 3 DM register synthesis (`dm_reg3`), TV-LED output IPT DM
//! synthesis (`build_output_dm`), Core 3 HDMI metadata word packing (`md_reg3`),
//! and G12B VPP GBR->YUV post-matrix derivation.

#![forbid(unsafe_code)]

use core::mem::size_of;

use crate::rpu::{
    DmData, DmExtBlock, RpuParsed, MAX_EXT_BLOCKS, MAX_EXT_PAYLOAD, MAX_MMR_COEFFS, MAX_PIVOTS,
    MAX_POLY_PIECES,
};
use crate::tm_lut::pq12_to_l;
use crate::vsvdb::VsvdbInfo;
use crate::Error;

/// Signal format identifiers matching `enum dovi_signal_format` in `include/dovi_abi.h`.
#[repr(i32)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SignalFormat {
    Invalid = -1,
    Dovi = 0,
    Hdr10 = 1,
    Sdr = 2,
    DoviLl = 3,
    Hlg = 4,
    Hdr10Plus = 5,
    Sdr2020 = 6,
    Sdr10 = 8,
}

impl SignalFormat {
    pub const fn from_i32(v: i32) -> Self {
        match v {
            0 => Self::Dovi,
            1 => Self::Hdr10,
            2 => Self::Sdr,
            3 => Self::DoviLl,
            4 => Self::Hlg,
            5 => Self::Hdr10Plus,
            6 => Self::Sdr2020,
            8 => Self::Sdr10,
            _ => Self::Invalid,
        }
    }
}

/// Core 3 hardware output operating modes matching `enum dovi_core3_op_mode`.
#[repr(i32)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Core3OpMode {
    /// IPT 12-bit 4:4:4 bypass.
    Ipt12b444 = 0,
    /// IPT 12-bit tunneled over RGB 8-bit (legacy OMap bypass).
    IptTunnelRgb8 = 1,
    /// HDR10 / LLDV PQ 10/12-bit (internal rgb2yuv for HDR10; DIAG_CTRL tap for LLDV).
    Hdr10Rgb10 = 2,
    /// Deep-color SDR 10-bit.
    SdrRgb10 = 3,
    /// SDR 8-bit.
    SdrRgb8 = 4,
    /// YCC / IPT 12-bit tunneled over RGB 8-bit (v2.6 TV-LED standard).
    YccTunnelRgb8 = 5,
}

/// Color space identifiers matching `enum dovi_color_space`.
#[repr(i32)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ColorSpace {
    Yuv = 0,
    Rgb = 1,
    Ipt = 2,
}

/// Signal range identifiers matching `enum dovi_signal_range`.
#[repr(i32)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SignalRange {
    Smpte = 0,
    Full = 1,
    Sdi = 2,
}

/// Core 3 diagnostic tap control values (`DOLBY_CORE3_DIAG_CTRL` / VCBUS `0x36f8`).
pub const CORE3_DIAG_NONE: u32 = 0x00;
pub const CORE3_DIAG_LLDV_RGB444: u32 = 0x03;
pub const CORE3_DIAG_LLDV_YUV422: u32 = 0x20;

/// Core 1 DM registers matching `struct dovi_dm_reg_ipcore1` (108 bytes / `0x6c`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct DmRegIpcore1 {
    pub s_range: u32,
    pub s_range_inverse: u32,
    pub frame_fmt1: u32,
    pub frame_fmt2: u32,
    pub frame_pixel_def: u32,
    pub y2rgb_coeff1: u32,
    pub y2rgb_coeff2: u32,
    pub y2rgb_coeff3: u32,
    pub y2rgb_coeff4: u32,
    pub y2rgb_coeff5: u32,
    pub y2rgb_off1: u32,
    pub y2rgb_off2: u32,
    pub y2rgb_off3: u32,
    pub eotf: u32,
    pub a2b_coeff1: u32,
    pub a2b_coeff2: u32,
    pub a2b_coeff3: u32,
    pub a2b_coeff4: u32,
    pub a2b_coeff5: u32,
    pub c2d_coeff1: u32,
    pub c2d_coeff2: u32,
    pub c2d_coeff3: u32,
    pub c2d_coeff4: u32,
    pub c2d_coeff5: u32,
    pub c2d_off: u32,
    pub active_left_top: u32,
    pub active_bottom_right: u32,
}

/// Core 2 (OSD/Graphics) DM registers matching `struct dovi_dm_reg_ipcore2` (96 bytes / `0x60`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct DmRegIpcore2 {
    pub s_range: u32,
    pub s_range_inverse: u32,
    pub y2rgb_coeff1: u32,
    pub y2rgb_coeff2: u32,
    pub y2rgb_coeff3: u32,
    pub y2rgb_coeff4: u32,
    pub y2rgb_coeff5: u32,
    pub y2rgb_off1: u32,
    pub y2rgb_off2: u32,
    pub y2rgb_off3: u32,
    pub frame_fmt: u32,
    pub eotf: u32,
    pub a2b_coeff1: u32,
    pub a2b_coeff2: u32,
    pub a2b_coeff3: u32,
    pub a2b_coeff4: u32,
    pub a2b_coeff5: u32,
    pub c2d_coeff1: u32,
    pub c2d_coeff2: u32,
    pub c2d_coeff3: u32,
    pub c2d_coeff4: u32,
    pub c2d_coeff5: u32,
    pub c2d_off: u32,
    pub vdr_res: u32,
}

/// CTA-861.3 Dynamic Range and Mastering InfoFrame matching `struct dovi_hdr10_infoframe` (29 bytes).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Hdr10InfoFrame {
    pub type_code: u8,
    pub version_number: u8,
    pub len_of_info_frame: u8,
    pub data_byte1: u8,
    pub data_byte2: u8,
    pub primaries_x_0_lsb: u8,
    pub primaries_x_0_msb: u8,
    pub primaries_y_0_lsb: u8,
    pub primaries_y_0_msb: u8,
    pub primaries_x_1_lsb: u8,
    pub primaries_x_1_msb: u8,
    pub primaries_y_1_lsb: u8,
    pub primaries_y_1_msb: u8,
    pub primaries_x_2_lsb: u8,
    pub primaries_x_2_msb: u8,
    pub primaries_y_2_lsb: u8,
    pub primaries_y_2_msb: u8,
    pub white_point_x_lsb: u8,
    pub white_point_x_msb: u8,
    pub white_point_y_lsb: u8,
    pub white_point_y_msb: u8,
    pub max_display_mastering_lum_lsb: u8,
    pub max_display_mastering_lum_msb: u8,
    pub min_display_mastering_lum_lsb: u8,
    pub min_display_mastering_lum_msb: u8,
    pub max_content_light_level_lsb: u8,
    pub max_content_light_level_msb: u8,
    pub max_frame_avg_light_level_lsb: u8,
    pub max_frame_avg_light_level_msb: u8,
}

/// Static HDR10 mastering metadata input matching `struct dovi_hdr10_param`.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Hdr10Param {
    pub min_display_mastering_lum: u32,
    pub max_display_mastering_lum: u32,
    pub r_x: u16,
    pub r_y: u16,
    pub g_x: u16,
    pub g_y: u16,
    pub b_x: u16,
    pub b_y: u16,
    pub w_x: u16,
    pub w_y: u16,
    pub max_content_light_level: u16,
    pub max_frame_avg_light_level: u16,
}

/// Core 3 Output DM registers matching `struct dovi_dm_reg_ipcore3` (104 bytes / `0x68`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct DmRegIpcore3 {
    pub d2c_coeff1: u32,
    pub d2c_coeff2: u32,
    pub d2c_coeff3: u32,
    pub d2c_coeff4: u32,
    pub d2c_coeff5: u32,
    pub b2a_coeff1: u32,
    pub b2a_coeff2: u32,
    pub b2a_coeff3: u32,
    pub b2a_coeff4: u32,
    pub b2a_coeff5: u32,
    pub eotf_param1: u32,
    pub eotf_param2: u32,
    pub ipt_scale: u32,
    pub ipt_off1: u32,
    pub ipt_off2: u32,
    pub ipt_off3: u32,
    pub output_range1: u32,
    pub output_range2: u32,
    pub rgb2yuv_coeff_reg1: u32,
    pub rgb2yuv_coeff_reg2: u32,
    pub rgb2yuv_coeff_reg3: u32,
    pub rgb2yuv_coeff_reg4: u32,
    pub rgb2yuv_coeff_reg5: u32,
    pub rgb2yuv_off0: u32,
    pub rgb2yuv_off1: u32,
    pub rgb2yuv_off2: u32,
}

/// Core 3 HDMI metadata words matching `struct dovi_md_reg_ipcore3` (2,052 bytes / `0x804`).
#[repr(C)]
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MdRegIpcore3 {
    pub raw_metadata: [u32; 512],
    pub size: u32,
}

impl Default for MdRegIpcore3 {
    fn default() -> Self {
        Self {
            raw_metadata: [0; 512],
            size: 0,
        }
    }
}

/// Synthesized Core 3 output configuration.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Core3Config {
    pub dm_reg3: DmRegIpcore3,
    pub core3_op_mode: i32,
    pub core3_diag_ctrl: u32,
    pub core3_bypass_omap: bool,
    pub dovi_ll_enable: bool,
}

/// G12B VPP GBR->YUV post-matrix registers (`VPP_MATRIX_COEF*`, `OFFSET*`, `CLIP`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct VppPostMatrix {
    pub coef00_01: u32,
    pub coef02_10: u32,
    pub coef11_12: u32,
    pub coef20_21: u32,
    pub coef22: u32,
    pub offset0_1: u32,
    pub offset2: u32,
    pub pre_offset0_1: u32,
    pub pre_offset2: u32,
    pub clip_bits: u32,
}

/// Fixed-point composer config matching `struct dovi_rpu_ext_config_fixpt_main` (1,800 bytes / `0x708`).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RpuExtConfigFixptMain {
    pub rpu_vdr_bit_depth: u32,
    pub rpu_bl_bit_depth: u32,
    pub rpu_el_bit_depth: u32,
    pub coefficient_log2_denom: u32,
    pub num_pivots: [u32; 3],
    pub pivot_value: [[u32; MAX_PIVOTS]; 3],
    pub mapping_idc: [u32; 3],
    pub poly_order: [[u32; MAX_POLY_PIECES]; 3],
    pub poly_coef_int: [[[i32; 3]; MAX_POLY_PIECES]; 3],
    pub poly_coef: [[[u32; 3]; MAX_POLY_PIECES]; 3],
    pub mmr_order: [u32; 2],
    pub mmr_coef_int: [[i32; MAX_MMR_COEFFS]; 2],
    pub mmr_coef: [[u32; MAX_MMR_COEFFS]; 2],
    pub nlq_method_idc: u8,
    pub disable_residual_flag: u8,
    pub el_spatial_resampling_filter_flag: u8,
    pub bl_video_full_range_flag: u8,
    pub nlq_offset: [u32; 3],
    pub nlq_coeff_int: [[i32; 3]; 3],
    pub nlq_coeff: [[u32; 3]; 3],
    pub spatial_resampling_filter_flag: u32,
    pub spatial_resampling_explicit_filter_flag: u32,
    pub spatial_filter_reserved: u32,
    pub spatial_filter_mode: [u32; 8],
    pub spatial_filter_extra: [u32; 2],
    pub spatial_filter_coeff: [i32; 120],
}

impl Default for RpuExtConfigFixptMain {
    fn default() -> Self {
        Self {
            rpu_vdr_bit_depth: 0,
            rpu_bl_bit_depth: 0,
            rpu_el_bit_depth: 0,
            coefficient_log2_denom: 0,
            num_pivots: [0; 3],
            pivot_value: [[0; MAX_PIVOTS]; 3],
            mapping_idc: [0; 3],
            poly_order: [[0; MAX_POLY_PIECES]; 3],
            poly_coef_int: [[[0; 3]; MAX_POLY_PIECES]; 3],
            poly_coef: [[[0; 3]; MAX_POLY_PIECES]; 3],
            mmr_order: [0; 2],
            mmr_coef_int: [[0; MAX_MMR_COEFFS]; 2],
            mmr_coef: [[0; MAX_MMR_COEFFS]; 2],
            nlq_method_idc: 0,
            disable_residual_flag: 0,
            el_spatial_resampling_filter_flag: 0,
            bl_video_full_range_flag: 0,
            nlq_offset: [0; 3],
            nlq_coeff_int: [[0; 3]; 3],
            nlq_coeff: [[0; 3]; 3],
            spatial_resampling_filter_flag: 0,
            spatial_resampling_explicit_filter_flag: 0,
            spatial_filter_reserved: 0,
            spatial_filter_mode: [0; 8],
            spatial_filter_extra: [0; 2],
            spatial_filter_coeff: [0; 120],
        }
    }
}

/// Core 1 Composer hardware registers matching `struct dovi_composer_reg_ipcore` (692 bytes / `0x2b4`).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ComposerRegIpcore {
    pub composer_mode: u32,
    pub vdr_resolution: u32,
    pub bit_depth: u32,
    pub coefficient_log2_denominator: u32,
    pub bl_num_pivots_y: u32,
    pub bl_pivot: [u32; 5],
    pub bl_order: u32,
    pub bl_coefficient_y: [[u32; 3]; 8],
    pub el_nlq_offset_y: u32,
    pub el_coefficient_y: [u32; 3],
    pub mapping_idc_u: u32,
    pub bl_num_pivots_u: u32,
    pub bl_pivot_u: [u32; 3],
    pub bl_order_u: u32,
    pub bl_coefficient_u: [[u32; 3]; 4],
    pub mmr_coefficient_u: [[u32; 2]; 22],
    pub mmr_order_u: u32,
    pub el_nlq_offset_u: u32,
    pub el_coefficient_u: [u32; 3],
    pub mapping_idc_v: u32,
    pub bl_num_pivots_v: u32,
    pub bl_pivot_v: [u32; 3],
    pub bl_order_v: u32,
    pub bl_coefficient_v: [[u32; 3]; 4],
    pub mmr_coefficient_v: [[u32; 2]; 22],
    pub mmr_order_v: u32,
    pub el_nlq_off_v: u32,
    pub el_coefficient_v: [u32; 3],
}

impl Default for ComposerRegIpcore {
    fn default() -> Self {
        Self {
            composer_mode: 0,
            vdr_resolution: 0,
            bit_depth: 0,
            coefficient_log2_denominator: 0,
            bl_num_pivots_y: 0,
            bl_pivot: [0; 5],
            bl_order: 0,
            bl_coefficient_y: [[0; 3]; 8],
            el_nlq_offset_y: 0,
            el_coefficient_y: [0; 3],
            mapping_idc_u: 0,
            bl_num_pivots_u: 0,
            bl_pivot_u: [0; 3],
            bl_order_u: 0,
            bl_coefficient_u: [[0; 3]; 4],
            mmr_coefficient_u: [[0; 2]; 22],
            mmr_order_u: 0,
            el_nlq_offset_u: 0,
            el_coefficient_u: [0; 3],
            mapping_idc_v: 0,
            bl_num_pivots_v: 0,
            bl_pivot_v: [0; 3],
            bl_order_v: 0,
            bl_coefficient_v: [[0; 3]; 4],
            mmr_coefficient_v: [[0; 2]; 22],
            mmr_order_v: 0,
            el_nlq_off_v: 0,
            el_coefficient_v: [0; 3],
        }
    }
}

const _: () = assert!(size_of::<RpuExtConfigFixptMain>() == 0x708);
const _: () = assert!(size_of::<ComposerRegIpcore>() == 0x2b4);
const _: () = assert!(size_of::<DmRegIpcore1>() == 0x6c);
const _: () = assert!(size_of::<DmRegIpcore2>() == 0x60);
const _: () = assert!(size_of::<DmRegIpcore3>() == 0x68);
const _: () = assert!(size_of::<MdRegIpcore3>() == 0x804);
const _: () = assert!(size_of::<Hdr10InfoFrame>() == 29);

/// LMS -> ICtCp_DM (Q12, `GetLms2IctcpDmM33` `0x178e0`) for Core 1A & Core 2A `c2d`.
pub const K_LMS_TO_ICTCP_DM_Q12: [i16; 9] = [
    2048, 2048, 0,
    3305, -6806, 3501,
    17933, -17390, -543,
];

/// ICtCp_DM -> LMS (Q14, `GetIctcpDm2LmsM33` `0x17914`) for Core 3 `d2c`.
pub const K_ICTCP_DM_TO_LMS_Q14: [i16; 9] = [
    16384, 282, 1819,
    16384, -282, -1819,
    16384, 18351, -5253,
];

/// Profile 5 Core 1A LMS -> LMS `CT(0.04) * inv(CT(0.02))` (Q14).
pub const K_LMS_INV_CT_RATIO_Q14: [i16; 9] = [
    15686, 349, 349,
    349, 15686, 349,
    349, 349, 15686,
];

/// TV-LED Core 3 LMS -> LMS crosstalk ratio `CT(0.02) * inv(CT(0.04))` (Q14, `RE_CT2RIGHT_M33`).
pub const K_TVLED_CT_RATIO_Q14: [i16; 9] = [
    17128, -373, -373,
    -373, 17129, -373,
    -373, -373, 17129,
];

/// LMS -> IPT (Q12, matches `GetLms2IptM33Fxp`) for Core 3 TV-LED `rgb2yuv` ONLY.
pub const K_LMS_TO_IPT_Q12: [i16; 9] = [
    1638, 1638, 819,
    18248, -19870, 1622,
    3300, 1463, -4763,
];

/// LMS_CT(0.04) -> Rec.2020 RGB (Q12, `DE_CT2LEFT_rounded(1311)` fallback for HDR10 / !vsvdb LLDV).
pub const K_LMS_TO_BT2020_RGB_CT_Q12: [i16; 9] = [
    14078, -10268, 286,
    -3240, 8125, -788,
    -105, -406, 4607,
];

/// Rec.2020 RGB -> YCbCr SMPTE (Q15, truncated per `GetRgb2YuvM33NarrowFxp`).
pub const K_BT2020_RGB_TO_YCC_Q15: [i16; 9] = [
    7365, 19009, 1662,
    -4005, -10336, 14339,
    14339, -13187, -1154,
];

/// Identity 3x3 (Q0, shift 0) for LLDV RGB444 `rgb2yuv`.
pub const K_IDENTITY_Q0: [i16; 9] = [
    1, 0, 0,
    0, 1, 0,
    0, 0, 1,
];

/// LMS_CT(0.04) -> Rec.709 RGB (Q12, `DE_CT2LEFT_rounded(1311)` for SDR).
pub const K_LMS_TO_BT709_RGB_CT_Q12: [i16; 9] = [
    25289, -21796, 603,
    -5424, 10487, -967,
    -47, -1085, 5229,
];

/// Rec.709 RGB -> YCbCr SMPTE (Q15).
pub const K_BT709_RGB_TO_YCC_Q15: [i16; 9] = [
    5961, 20051, 2023,
    -3288, -11054, 14339,
    14339, -13026, -1316,
];

/// Rec.709 RGB -> LMS * CT(0.04) (Q15, HPE D65 `InitSrcSigEnvSec` for Core 2A SDR OSD `a2b`).
pub const K_BT709_RGB_TO_LMS_CT_Q15: [i16; 9] = [
    9691, 20416, 2660,
    5118, 23830, 3819,
    1150, 5131, 26485,
];

/// TV-LED output DM `ycc_to_rgb_coef` (Q13 `InvM33(k_lms_to_ipt_q12)`).
pub const K_OUT_DM_IPT_TO_LMS_Q13: [i16; 9] = [
    8194, 799, 1681,
    8194, -933, 1091,
    8194, 267, -5545,
];

/// TV-LED output DM `rgb_to_lms_coef` (Q14 inverse `CT(0.02)^{-1}` for sink un-crosstalk).
pub const K_OUT_DM_CT002_INV_Q14: [i16; 9] = [
    17080, -348, -348,
    -348, 17080, -348,
    -348, -348, 17080,
];

/// Packs a 3x3 signed 16-bit matrix and shift value into 5 hardware 32-bit registers.
#[inline]
pub const fn pack_m33_regs(m: &[i16; 9], shift: u16) -> [u32; 5] {
    [
        ((m[0] as u16) as u32) | (((m[1] as u16) as u32) << 16),
        ((m[2] as u16) as u32) | (((m[3] as u16) as u32) << 16),
        ((m[4] as u16) as u32) | (((m[5] as u16) as u32) << 16),
        ((m[6] as u16) as u32) | (((m[7] as u16) as u32) << 16),
        ((m[8] as u16) as u32) | ((shift as u32) << 16),
    ]
}

/// Signed saturating division matching `dovi_sdiv` in `src/dovi_ctrl.c`.
#[inline]
fn dovi_sdiv(num: i64, den: i32) -> i32 {
    if den == 0 {
        return i32::MAX;
    }
    let q = num / (den as i64);
    if q > i32::MAX as i64 {
        i32::MAX
    } else if q < i32::MIN as i64 {
        i32::MIN
    } else {
        q as i32
    }
}

/// Normalizes a 64-bit 3x3 matrix into signed 16-bit entries, matching
/// `Adjust64M33ScaleTo16M33` (`rounded=false`) and `Adjust64M33ScaleTo16M33Rounded`
/// (`rounded=true`, signed half-away-from-zero).
pub fn adjust64_m33_scale_to_16(m64: &[i64; 9], scale: u16, rounded: bool) -> ([i16; 9], u16) {
    let mut max_abs = 0u64;
    for &v in m64 {
        let a = v.unsigned_abs();
        if a > max_abs {
            max_abs = a;
        }
    }
    let mut shift = 0u32;
    while shift < 48 && (max_abs >> shift) > 32767 {
        shift += 1;
    }
    let half = if rounded && shift > 0 { 1i64 << (shift - 1) } else { 0 };
    let mut out = [0i16; 9];
    for i in 0..9 {
        let mut v = m64[i];
        if rounded && shift > 0 {
            v = v.wrapping_add(if v > 0 { half } else { -half });
        }
        v >>= shift;
        out[i] = v.clamp(i16::MIN as i64, i16::MAX as i64) as i16;
    }
    let out_scale = scale.saturating_sub(shift as u16);
    (out, out_scale)
}

/// Left-multiplies a 3x3 `RGB -> LMS` matrix by `CT(0.04)` (`c = 1311/32768`)
/// and normalizes to signed 16-bit with rounding (`GetRgb2LmsCtWpM33Fxp`).
pub fn apply_ct04_left(m: &[i16; 9], s_in: u16) -> ([i16; 9], u16) {
    const C: i64 = 1311;
    const DIAG: i64 = 32768 - 3 * C; // 28835
    let mut col_sum = [0i64; 3];
    for j in 0..3 {
        col_sum[j] = (m[j] as i64) + (m[3 + j] as i64) + (m[6 + j] as i64);
    }
    let mut out64 = [0i64; 9];
    for i in 0..3 {
        for j in 0..3 {
            out64[3 * i + j] = (m[3 * i + j] as i64) * DIAG + col_sum[j] * C;
        }
    }
    adjust64_m33_scale_to_16(&out64, s_in.saturating_add(15), true)
}

/// Removes `CT(0.04)` (`c = 1311/32768`) from the left of an `LMS -> RGB` matrix
/// (`DE_CT2LEFT_rounded` at `0x15654`).
pub fn de_ct2left_rounded(m: &[i16; 9], s_in: u16) -> ([i16; 9], u16) {
    const C: i64 = 1311;
    const DENOM: i64 = 32768 - 3 * C; // 28835
    const HALF: i64 = (DENOM + 1) >> 1; // 14418
    let mut q64 = [0i64; 9];
    for i in 0..3 {
        let row_sum = (m[3 * i] as i64) + (m[3 * i + 1] as i64) + (m[3 * i + 2] as i64);
        for j in 0..3 {
            let num = (m[3 * i + j] as i64) * 32768 - row_sum * C;
            let n12 = num.wrapping_mul(4096);
            let bias = if num > 0 { HALF } else { -HALF };
            q64[3 * i + j] = (n12.wrapping_add(bias) / DENOM) as i32 as i64;
        }
    }
    adjust64_m33_scale_to_16(&q64, s_in.saturating_add(12), true)
}

/// Derives Core 3 LLDV `b2a` (`LMS_CT(0.04) -> Target RGB`) from 8 VSVDB Q26 primaries
/// (`GetRgb2XyzM33ByPrims` -> HPE D65 `GetRgb2LmsByPrimsM33Fxp` -> `InvM33` -> `DE_CT2LEFT_rounded(1311)`).
pub fn vsvdb_lms_to_rgb_b2a(vsvdb: &VsvdbInfo) -> ([i16; 9], u16) {
    const HPE_Q28: [i64; 9] = [
        0x0667_6031, 0x0b52_4d33, -0x014a_facb,
        -0x039e_eac2, 0x12a5_21f6, 0x00bb_30bc,
        0, 0, 0x0eb1_0ca5,
    ];
    if !vsvdb.valid || vsvdb.wy == 0 {
        return (K_LMS_TO_BT2020_RGB_CT_Q12, 12);
    }

    let rx = vsvdb.rx as i64;
    let ry = vsvdb.ry as i64;
    let gx = vsvdb.gx as i64;
    let gy = vsvdb.gy as i64;
    let bx = vsvdb.bx as i64;
    let by = vsvdb.by as i64;
    let wx = vsvdb.wx as i64;
    let wy = vsvdb.wy as i64;

    let dx_rb = rx - bx;
    let dy_rb = ry - by;
    let dx_gb = gx - bx;
    let dy_gb = gy - by;
    let det52 = dy_gb.wrapping_mul(dx_rb).wrapping_sub(dy_rb.wrapping_mul(dx_gb));
    let det26 = (det52 >> 26) as i32;
    if det26 == 0 {
        return (K_LMS_TO_BT2020_RGB_CT_Q12, 12);
    }

    let dx_wb = wx - bx;
    let dy_wb = wy - by;
    let lr = dy_gb
        .wrapping_mul(dx_wb)
        .wrapping_sub(dx_gb.wrapping_mul(dy_wb))
        .wrapping_div(det26 as i64);
    let lg = dx_rb
        .wrapping_mul(dy_wb)
        .wrapping_sub(dy_rb.wrapping_mul(dx_wb))
        .wrapping_div(det26 as i64);
    let sr = lr.wrapping_mul(1i64 << 26).wrapping_div(wy);
    let sg = lg.wrapping_mul(1i64 << 26).wrapping_div(wy);
    let sb = (1i64 << 52)
        .wrapping_sub(lr.wrapping_add(lg).wrapping_mul(1i64 << 26))
        .wrapping_div(wy);

    let rz = (1i32 << 26).wrapping_sub(vsvdb.rx).wrapping_sub(vsvdb.ry) as i64;
    let gz = (1i32 << 26).wrapping_sub(vsvdb.gx).wrapping_sub(vsvdb.gy) as i64;
    let bz = (1i32 << 26).wrapping_sub(vsvdb.bx).wrapping_sub(vsvdb.by) as i64;

    let rgb2xyz = [
        ((sr.wrapping_mul(rx) as u64) >> 26) as i32,
        ((sg.wrapping_mul(gx) as u64) >> 26) as i32,
        ((sb.wrapping_mul(bx) as u64) >> 26) as i32,
        ((sr.wrapping_mul(ry) as u64) >> 26) as i32,
        ((sg.wrapping_mul(gy) as u64) >> 26) as i32,
        ((sb.wrapping_mul(by) as u64) >> 26) as i32,
        ((sr.wrapping_mul(rz) as u64) >> 26) as i32,
        ((sg.wrapping_mul(gz) as u64) >> 26) as i32,
        ((sb.wrapping_mul(bz) as u64) >> 26) as i32,
    ];

    let mut m64 = [0i64; 9];
    for i in 0..3 {
        for j in 0..3 {
            let acc = HPE_Q28[3 * i].wrapping_mul(rgb2xyz[j] as i64)
                .wrapping_add(HPE_Q28[3 * i + 1].wrapping_mul(rgb2xyz[3 + j] as i64))
                .wrapping_add(HPE_Q28[3 * i + 2].wrapping_mul(rgb2xyz[6 + j] as i64));
            m64[3 * i + j] = acc >> 23;
        }
    }

    let (rgb2lms, s_lms) = adjust64_m33_scale_to_16(&m64, 31, false);

    // InvM33(rgb2lms, lms2rgb, s_lms, s_lms)
    let a = rgb2lms[0] as i64;
    let b = rgb2lms[1] as i64;
    let c = rgb2lms[2] as i64;
    let d = rgb2lms[3] as i64;
    let e = rgb2lms[4] as i64;
    let f = rgb2lms[5] as i64;
    let g = rgb2lms[6] as i64;
    let h = rgb2lms[7] as i64;
    let k = rgb2lms[8] as i64;
    let cof = [
        e * k - f * h, -(b * k - c * h), b * f - c * e,
        -(d * k - f * g), a * k - c * g, -(a * f - c * d),
        d * h - e * g, -(a * h - b * g), a * e - b * d,
    ];
    let det = a * cof[0] + b * cof[3] + c * cof[6];
    if det == 0 {
        return (K_LMS_TO_BT2020_RGB_CT_Q12, 12);
    }

    let sh = ((2 * (s_lms as u32)) + 3).min(34);
    let mut tmp = [0i32; 9];
    let mut hi = 0i32;
    let mut lo = -1i32;
    for i in 0..9 {
        let num = (cof[i] as u64).wrapping_shl(sh) as i64;
        let q = num.wrapping_div(det);
        let u = (((q as u64) >> 2).wrapping_add(1)) >> 1;
        let w = (u as u32) as i32;
        tmp[i] = w;
        if w > hi {
            hi = w;
        }
        if w < lo {
            lo = w;
        }
    }

    let mut d_sh = 0u32;
    while hi >= 32768 || lo < -32768 {
        hi = ((hi as u32) >> 1) as i32;
        lo >>= 1;
        d_sh += 1;
    }

    let mut lms2rgb = [0i16; 9];
    for i in 0..9 {
        let v = if d_sh > 0 {
            ((tmp[i] >> (d_sh - 1)).wrapping_add(1)) >> 1
        } else {
            tmp[i]
        };
        lms2rgb[i] = v.clamp(i16::MIN as i32, i16::MAX as i32) as i16;
    }
    let s_inv = s_lms.saturating_sub(d_sh as u16);
    de_ct2left_rounded(&lms2rgb, s_inv)
}

fn compute_yuv2rgb_offsets(m: &[i16; 9], off_y: u32, off_uv: u32) -> [u32; 3] {
    let mut out = [0u32; 3];
    for r in 0..3 {
        let acc = (m[3 * r] as i64) * (off_y as i64)
            + ((m[3 * r + 1] as i64) + (m[3 * r + 2] as i64)) * (off_uv as i64);
        out[r] = ((acc as u64) >> 16) as u32;
    }
    out
}

fn get_signal_range(bit_depth: u32, range_type: SignalRange) -> (u16, u16) {
    let bd = bit_depth.clamp(8, 16);
    match range_type {
        SignalRange::Smpte => ((16u32 << (bd - 8)) as u16, (219u32 << (bd - 8)) as u16),
        SignalRange::Full => (0, ((1u32 << bd) - 1) as u16),
        SignalRange::Sdi => {
            let mn = 1u32 << (bd - 8);
            let mx = if bd >= 10 { 1019u32 << (bd - 10) } else { 254 };
            (mn as u16, (mx - mn) as u16)
        }
    }
}

fn compute_cvm_bypass_norm(bit_depth: u32, is_full_range: bool) -> ([u32; 3], u32) {
    if bit_depth == 0 {
        return ([0; 3], i32::MAX as u32);
    }
    let bd = bit_depth.min(16);
    let off0 = if is_full_range {
        0
    } else if bd >= 4 {
        1u32 << (bd - 4)
    } else {
        0
    };
    let off12 = 1u32 << (bd - 1);
    let denom = if is_full_range {
        ((1u32 << bd) - 1) as i32
    } else {
        let b = bd.max(8);
        (219u32 << (b - 8)) as i32
    };
    let scale = dovi_sdiv(0xffff_ffffi64, denom) as u32;
    ([off0, off12, off12], scale)
}

#[inline]
fn get_be16(p: &[u8], off: usize) -> u16 {
    u16::from_be_bytes([p[off], p[off + 1]])
}

/// Synthesizes Core 1A DM registers (`dm_reg1`) matching `dovi_control_path`
/// (`CommitMds2KsIMap`: `s_range` from `signal_full_range_flag` or FULL when `!dm`,
/// `frame_fmt1/2` from `ycc_to_rgb_offset[0] == 0`, `CT(0.04)` left-multiply on
/// non-IPT `a2b`, Profile 5 `CT(0.04)*inv(CT(0.02))`, and `ICtCp_DM` `c2d`).
pub fn synthesize_dm_reg1(dm: Option<&DmData>, src_format: SignalFormat) -> DmRegIpcore1 {
    let mut reg = DmRegIpcore1::default();
    let is_profile5_ipt = dm.map_or(false, |d| d.signal_color_space == ColorSpace::Ipt as u8);
    let src_bits = dm
        .filter(|d| d.signal_bit_depth >= 8)
        .map_or(12u32, |d| (d.signal_bit_depth as u32).min(16));
    let src_range_type = match dm {
        None => SignalRange::Full,
        Some(d) => match d.signal_full_range_flag {
            0 => SignalRange::Smpte,
            1 => SignalRange::Full,
            _ => SignalRange::Sdi,
        },
    };

    let (r_min, r_span) = get_signal_range(src_bits, src_range_type);
    reg.s_range = ((r_min as u32) << 16) | (r_span as u32);
    reg.s_range_inverse =
        dovi_sdiv(0xffff_ffffi64, ((r_span as u32) << (16 - src_bits)) as i32) as u32;

    let y2rgb = dm.map_or(
        [9574i16, 0, 13802, 9574, -1540, -5348, 9574, 17610, 0],
        |d| d.ycc_to_rgb_coef,
    );
    let (off_y, off_uv) = dm.map_or((16_777_216u32, 134_217_728u32), |d| {
        (d.ycc_to_rgb_offset[0], d.ycc_to_rgb_offset[1])
    });

    // CommitMds2KsIMap 0xedbc..0xedd4: is_full_range = (off_y == 0)
    let (norm_off, norm_scale) = compute_cvm_bypass_norm(src_bits, off_y == 0);
    reg.frame_fmt1 = norm_scale;
    reg.frame_fmt2 = (norm_off[0] & 0xffff) | ((norm_off[1] & 0xffff) << 16);
    reg.frame_pixel_def = norm_off[2];
    let p_y2r = pack_m33_regs(&y2rgb, 13);
    reg.y2rgb_coeff1 = p_y2r[0];
    reg.y2rgb_coeff2 = p_y2r[1];
    reg.y2rgb_coeff3 = p_y2r[2];
    reg.y2rgb_coeff4 = p_y2r[3];
    reg.y2rgb_coeff5 = p_y2r[4];

    let rgb_off = compute_yuv2rgb_offsets(&y2rgb, off_y, off_uv);
    reg.y2rgb_off1 = rgb_off[0];
    reg.y2rgb_off2 = rgb_off[1];
    reg.y2rgb_off3 = rgb_off[2];

    reg.eotf = match src_format {
        SignalFormat::Sdr | SignalFormat::Sdr10 | SignalFormat::Sdr2020 | SignalFormat::Hlg => 0,
        _ => 1,
    };

    // Bug 3: Core 1A a2b — Profile 5 uses CT(0.04)*inv(CT(0.02)) Q14;
    // non-IPT inputs left-multiply RPU rgb_to_lms by CT(0.04) -> Q15.
    let p_a2b = if is_profile5_ipt {
        pack_m33_regs(&K_LMS_INV_CT_RATIO_Q14, 14)
    } else {
        let base_rgb2lms = dm.map_or(
            [7222i16, 8771, 390, 2654, 12430, 1300, 0, 422, 15962],
            |d| d.rgb_to_lms_coef,
        );
        let (ct_m, ct_s) = apply_ct04_left(&base_rgb2lms, 14);
        pack_m33_regs(&ct_m, ct_s)
    };
    reg.a2b_coeff1 = p_a2b[0];
    reg.a2b_coeff2 = p_a2b[1];
    reg.a2b_coeff3 = p_a2b[2];
    reg.a2b_coeff4 = p_a2b[3];
    reg.a2b_coeff5 = p_a2b[4];

    // Bug 2: Core 1A c2d is unconditionally LMS -> ICtCp_DM (Q12)
    let p_c2d = pack_m33_regs(&K_LMS_TO_ICTCP_DM_Q12, 12);
    reg.c2d_coeff1 = p_c2d[0];
    reg.c2d_coeff2 = p_c2d[1];
    reg.c2d_coeff3 = p_c2d[2];
    reg.c2d_coeff4 = p_c2d[3];
    reg.c2d_coeff5 = p_c2d[4];
    reg.c2d_off = 0;

    if let Some(d) = dm {
        let n = (d.num_ext_blocks as usize).min(MAX_EXT_BLOCKS);
        for i in 0..n {
            let blk = &d.ext_blocks[i];
            if blk.level == 5 && blk.length >= 8 {
                let left = get_be16(&blk.payload, 0) as u32;
                let right = get_be16(&blk.payload, 2) as u32;
                let top = get_be16(&blk.payload, 4) as u32;
                let bot = get_be16(&blk.payload, 6) as u32;
                reg.active_left_top = (top << 16) | left;
                reg.active_bottom_right = (bot << 16) | right;
                break;
            }
        }
    }

    reg
}

/// Synthesizes Core 2A (SDR BT.709 sRGB OSD) DM registers (`dm_reg2`),
/// using Q15 `K_BT709_RGB_TO_LMS_CT_Q15` (`a2b`) and Q12 `K_LMS_TO_ICTCP_DM_Q12` (`c2d`).
pub fn synthesize_dm_reg2(osd_width: u32, osd_height: u32) -> DmRegIpcore2 {
    let gw = if osd_width != 0 { osd_width } else { 1920 };
    let gh = if osd_height != 0 { osd_height } else { 1080 };
    let g_span = 255u32;
    let id_q13 = [8192i16, 0, 0, 0, 8192, 0, 0, 0, 8192];
    let p_y2r = pack_m33_regs(&id_q13, 13);
    let p_a2b = pack_m33_regs(&K_BT709_RGB_TO_LMS_CT_Q15, 15);
    let p_c2d = pack_m33_regs(&K_LMS_TO_ICTCP_DM_Q12, 12);

    DmRegIpcore2 {
        s_range: g_span,
        s_range_inverse: dovi_sdiv(0xffff_ffffi64, (g_span << 8) as i32) as u32,
        y2rgb_coeff1: p_y2r[0],
        y2rgb_coeff2: p_y2r[1],
        y2rgb_coeff3: p_y2r[2],
        y2rgb_coeff4: p_y2r[3],
        y2rgb_coeff5: p_y2r[4],
        y2rgb_off1: 0,
        y2rgb_off2: 0,
        y2rgb_off3: 0,
        frame_fmt: 0,
        eotf: 0,
        a2b_coeff1: p_a2b[0],
        a2b_coeff2: p_a2b[1],
        a2b_coeff3: p_a2b[2],
        a2b_coeff4: p_a2b[3],
        a2b_coeff5: p_a2b[4],
        c2d_coeff1: p_c2d[0],
        c2d_coeff2: p_c2d[1],
        c2d_coeff3: p_c2d[2],
        c2d_coeff4: p_c2d[3],
        c2d_coeff5: p_c2d[4],
        c2d_off: 0,
        vdr_res: (gw & 0x1fff) | ((gh & 0x1fff) << 13),
    }
}

/// Builds a 29-byte CTA-861.3 HDR10 InfoFrame.
/// Always uses BT.2020 + D65 display primaries unless `hdr10_in` supplies explicit primaries
/// (never overrides from sink VSVDB, matching `dovi.ko` `get_info_frame`).
pub fn build_hdr10_infoframe(
    dm: Option<&DmData>,
    hdr10_in: Option<&Hdr10Param>,
    out: &mut Hdr10InfoFrame,
) {
    *out = Hdr10InfoFrame {
        type_code: 0x87,
        version_number: 0x01,
        len_of_info_frame: 0x1a,
        data_byte1: 0x02, // SMPTE ST 2084
        data_byte2: 0x00,
        ..Hdr10InfoFrame::default()
    };

    let (rx, ry, gx, gy, bx, by, wx, wy) = if let Some(h) = hdr10_in.filter(|h| h.r_x > 0) {
        (h.r_x, h.r_y, h.g_x, h.g_y, h.b_x, h.b_y, h.w_x, h.w_y)
    } else {
        // BT.2020 + D65
        (35400u16, 14600, 8500, 39850, 6550, 2300, 15635, 16450)
    };

    // CTA-861.3 ordering: G, B, R, W
    out.primaries_x_0_lsb = (gx & 0xff) as u8;
    out.primaries_x_0_msb = (gx >> 8) as u8;
    out.primaries_y_0_lsb = (gy & 0xff) as u8;
    out.primaries_y_0_msb = (gy >> 8) as u8;
    out.primaries_x_1_lsb = (bx & 0xff) as u8;
    out.primaries_x_1_msb = (bx >> 8) as u8;
    out.primaries_y_1_lsb = (by & 0xff) as u8;
    out.primaries_y_1_msb = (by >> 8) as u8;
    out.primaries_x_2_lsb = (rx & 0xff) as u8;
    out.primaries_x_2_msb = (rx >> 8) as u8;
    out.primaries_y_2_lsb = (ry & 0xff) as u8;
    out.primaries_y_2_msb = (ry >> 8) as u8;
    out.white_point_x_lsb = (wx & 0xff) as u8;
    out.white_point_x_msb = (wx >> 8) as u8;
    out.white_point_y_lsb = (wy & 0xff) as u8;
    out.white_point_y_msb = (wy >> 8) as u8;

    let mut max_lum = 1000u16;
    let mut min_lum = 50u16;
    let mut max_cll = 0u16;
    let mut max_fall = 0u16;

    if let Some(d) = dm {
        let lmax = pq12_to_l(d.source_max_pq);
        let lmin = pq12_to_l(d.source_min_pq);
        max_lum = (lmax >> 18) as u16;
        min_lum = (((lmin as u64) * 10000) >> 18) as u16;

        let n = (d.num_ext_blocks as usize).min(MAX_EXT_BLOCKS);
        for i in 0..n {
            let blk = &d.ext_blocks[i];
            if blk.level == 6 && blk.length >= 8 {
                let l6_max = get_be16(&blk.payload, 0);
                let l6_min = get_be16(&blk.payload, 2);
                if l6_max != 0 || l6_min != 0 {
                    max_lum = l6_max;
                    min_lum = l6_min;
                }
                max_cll = get_be16(&blk.payload, 4);
                max_fall = get_be16(&blk.payload, 6);
                break;
            }
        }
    } else if let Some(h) = hdr10_in {
        max_lum = h.max_display_mastering_lum as u16;
        min_lum = h.min_display_mastering_lum as u16;
        max_cll = h.max_content_light_level;
        max_fall = h.max_frame_avg_light_level;
    }

    out.max_display_mastering_lum_lsb = (max_lum & 0xff) as u8;
    out.max_display_mastering_lum_msb = (max_lum >> 8) as u8;
    out.min_display_mastering_lum_lsb = (min_lum & 0xff) as u8;
    out.min_display_mastering_lum_msb = (min_lum >> 8) as u8;
    out.max_content_light_level_lsb = (max_cll & 0xff) as u8;
    out.max_content_light_level_msb = (max_cll >> 8) as u8;
    out.max_frame_avg_light_level_lsb = (max_fall & 0xff) as u8;
    out.max_frame_avg_light_level_msb = (max_fall >> 8) as u8;
}

/// Synthesizes Core 3 DM registers (`dm_reg3`), operating mode, and `DIAG_CTRL`
/// matching `dovi_control_path` in `src/dovi_ctrl.c`.
pub fn synthesize_core3(
    dst_format: SignalFormat,
    use_ll_flag: bool,
    ll_rgb_desired: bool,
    vsvdb: Option<&VsvdbInfo>,
) -> Core3Config {
    let dst_is_dv = matches!(dst_format, SignalFormat::Dovi | SignalFormat::DoviLl);
    let ll_mode = matches!(dst_format, SignalFormat::DoviLl)
        || (matches!(dst_format, SignalFormat::Dovi) && use_ll_flag);
    let tv_led = dst_is_dv && !ll_mode;

    // Bug 2: Core 3 d2c is unconditionally ICtCp_DM -> LMS (Q14)
    let d2c = pack_m33_regs(&K_ICTCP_DM_TO_LMS_Q14, 14);
    let mut reg = DmRegIpcore3 {
        d2c_coeff1: d2c[0],
        d2c_coeff2: d2c[1],
        d2c_coeff3: d2c[2],
        d2c_coeff4: d2c[3],
        d2c_coeff5: d2c[4],
        eotf_param1: 0,
        output_range2: 0,
        ..DmRegIpcore3::default()
    };

    let (op_mode, diag_ctrl) = if tv_led {
        let b2a = pack_m33_regs(&K_TVLED_CT_RATIO_Q14, 14);
        let r2y = pack_m33_regs(&K_LMS_TO_IPT_Q12, 12);
        reg.b2a_coeff1 = b2a[0];
        reg.b2a_coeff2 = b2a[1];
        reg.b2a_coeff3 = b2a[2];
        reg.b2a_coeff4 = b2a[3];
        reg.b2a_coeff5 = b2a[4];
        reg.eotf_param1 = 0x0000_0000;
        reg.eotf_param2 = 0x9c40_0000;
        reg.ipt_scale = 0x0000_0fff;
        reg.ipt_off1 = 0x0000_0000;
        reg.ipt_off2 = 0x0000_0800;
        reg.ipt_off3 = 0x0000_0800;
        reg.output_range1 = 0x0000_fff0;
        reg.rgb2yuv_coeff_reg1 = r2y[0];
        reg.rgb2yuv_coeff_reg2 = r2y[1];
        reg.rgb2yuv_coeff_reg3 = r2y[2];
        reg.rgb2yuv_coeff_reg4 = r2y[3];
        reg.rgb2yuv_coeff_reg5 = r2y[4];
        reg.rgb2yuv_off0 = 0x0000_0000;
        reg.rgb2yuv_off1 = 0x0000_0800;
        reg.rgb2yuv_off2 = 0x0000_0800;
        (Core3OpMode::YccTunnelRgb8, CORE3_DIAG_NONE)
    } else if ll_mode {
        let (b2a_m, b2a_s) = match vsvdb {
            Some(v) if v.valid => vsvdb_lms_to_rgb_b2a(v),
            _ => (K_LMS_TO_BT2020_RGB_CT_Q12, 12),
        };
        let b2a = pack_m33_regs(&b2a_m, b2a_s);
        reg.b2a_coeff1 = b2a[0];
        reg.b2a_coeff2 = b2a[1];
        reg.b2a_coeff3 = b2a[2];
        reg.b2a_coeff4 = b2a[3];
        reg.b2a_coeff5 = b2a[4];
        match vsvdb {
            Some(v) if v.valid => {
                reg.eotf_param1 = pq12_to_l(v.t_min_pq);
                reg.eotf_param2 = pq12_to_l(v.t_max_pq);
            }
            _ => {
                reg.eotf_param1 = 0x0000_0000;
                reg.eotf_param2 = 0x0fa0_0000; // 1000 nits Q18
            }
        }
        reg.output_range1 = 0x0001_0000;
        if ll_rgb_desired {
            let r2y = pack_m33_regs(&K_IDENTITY_Q0, 0);
            reg.ipt_scale = 0x0000_0fff;
            reg.ipt_off1 = 0x0000_0000;
            reg.ipt_off2 = 0x0000_0800;
            reg.ipt_off3 = 0x0000_0800;
            reg.rgb2yuv_coeff_reg1 = r2y[0];
            reg.rgb2yuv_coeff_reg2 = r2y[1];
            reg.rgb2yuv_coeff_reg3 = r2y[2];
            reg.rgb2yuv_coeff_reg4 = r2y[3];
            reg.rgb2yuv_coeff_reg5 = r2y[4];
            reg.rgb2yuv_off0 = 0x0000_0000;
            reg.rgb2yuv_off1 = 0x0000_0000;
            reg.rgb2yuv_off2 = 0x0000_0000;
            (Core3OpMode::Hdr10Rgb10, CORE3_DIAG_LLDV_RGB444)
        } else {
            let r2y = pack_m33_regs(&K_BT2020_RGB_TO_YCC_Q15, 15);
            reg.ipt_scale = 0x0000_0db0;
            reg.ipt_off1 = 0x0000_0100;
            reg.ipt_off2 = 0x0000_0800;
            reg.ipt_off3 = 0x0000_0800;
            reg.rgb2yuv_coeff_reg1 = r2y[0];
            reg.rgb2yuv_coeff_reg2 = r2y[1];
            reg.rgb2yuv_coeff_reg3 = r2y[2];
            reg.rgb2yuv_coeff_reg4 = r2y[3];
            reg.rgb2yuv_coeff_reg5 = r2y[4];
            reg.rgb2yuv_off0 = 0x0000_0100;
            reg.rgb2yuv_off1 = 0x0000_0800;
            reg.rgb2yuv_off2 = 0x0000_0800;
            (Core3OpMode::Hdr10Rgb10, CORE3_DIAG_LLDV_YUV422)
        }
    } else if matches!(dst_format, SignalFormat::Hdr10) {
        let b2a = pack_m33_regs(&K_LMS_TO_BT2020_RGB_CT_Q12, 12);
        let r2y = pack_m33_regs(&K_BT2020_RGB_TO_YCC_Q15, 15);
        reg.b2a_coeff1 = b2a[0];
        reg.b2a_coeff2 = b2a[1];
        reg.b2a_coeff3 = b2a[2];
        reg.b2a_coeff4 = b2a[3];
        reg.b2a_coeff5 = b2a[4];
        reg.eotf_param1 = 0x0000_0000;
        reg.eotf_param2 = 0x0fa0_0000; // 1000 nits Q18
        reg.ipt_scale = 0x0000_0db0;
        reg.ipt_off1 = 0x0000_0100;
        reg.ipt_off2 = 0x0000_0800;
        reg.ipt_off3 = 0x0000_0800;
        reg.output_range1 = 0x0001_0000;
        reg.rgb2yuv_coeff_reg1 = r2y[0];
        reg.rgb2yuv_coeff_reg2 = r2y[1];
        reg.rgb2yuv_coeff_reg3 = r2y[2];
        reg.rgb2yuv_coeff_reg4 = r2y[3];
        reg.rgb2yuv_coeff_reg5 = r2y[4];
        reg.rgb2yuv_off0 = 0x0000_0100;
        reg.rgb2yuv_off1 = 0x0000_0800;
        reg.rgb2yuv_off2 = 0x0000_0800;
        (Core3OpMode::Hdr10Rgb10, CORE3_DIAG_NONE)
    } else {
        let b2a = pack_m33_regs(&K_LMS_TO_BT709_RGB_CT_Q12, 12);
        let r2y = pack_m33_regs(&K_BT709_RGB_TO_YCC_Q15, 15);
        reg.b2a_coeff1 = b2a[0];
        reg.b2a_coeff2 = b2a[1];
        reg.b2a_coeff3 = b2a[2];
        reg.b2a_coeff4 = b2a[3];
        reg.b2a_coeff5 = b2a[4];
        reg.eotf_param1 = 0x0000_999a; // 0.15 nits Q18
        reg.eotf_param2 = 0x0190_0000; // 100 nits Q18
        reg.ipt_scale = 0x0000_0db0;
        reg.ipt_off1 = 0x0000_0100;
        reg.ipt_off2 = 0x0000_0800;
        reg.ipt_off3 = 0x0000_0800;
        reg.output_range1 = 0x0001_0000;
        reg.rgb2yuv_coeff_reg1 = r2y[0];
        reg.rgb2yuv_coeff_reg2 = r2y[1];
        reg.rgb2yuv_coeff_reg3 = r2y[2];
        reg.rgb2yuv_coeff_reg4 = r2y[3];
        reg.rgb2yuv_coeff_reg5 = r2y[4];
        reg.rgb2yuv_off0 = 0x0000_0100;
        reg.rgb2yuv_off1 = 0x0000_0800;
        reg.rgb2yuv_off2 = 0x0000_0800;
        let mode = if matches!(dst_format, SignalFormat::Sdr10) {
            Core3OpMode::SdrRgb10
        } else {
            Core3OpMode::SdrRgb8
        };
        (mode, CORE3_DIAG_NONE)
    };

    Core3Config {
        dm_reg3: reg,
        core3_op_mode: op_mode as i32,
        core3_diag_ctrl: diag_ctrl,
        core3_bypass_omap: false,
        dovi_ll_enable: ll_mode,
    }
}

/// Synthesizes legacy TV-LED `mode=1` (`IPT_TUNNEL_RGB8`) Core 3 OMap-bypass config
/// (`Commit2Dm3KsOMapBypass`: `ipt_scale = 0x0fff`, all other `dm_reg3` fields zero).
pub const fn synthesize_core3_tv_led_bypass() -> Core3Config {
    let reg = DmRegIpcore3 {
        d2c_coeff1: 0,
        d2c_coeff2: 0,
        d2c_coeff3: 0,
        d2c_coeff4: 0,
        d2c_coeff5: 0,
        b2a_coeff1: 0,
        b2a_coeff2: 0,
        b2a_coeff3: 0,
        b2a_coeff4: 0,
        b2a_coeff5: 0,
        eotf_param1: 0,
        eotf_param2: 0,
        ipt_scale: 0x0000_0fff,
        ipt_off1: 0,
        ipt_off2: 0,
        ipt_off3: 0,
        output_range1: 0,
        output_range2: 0,
        rgb2yuv_coeff_reg1: 0,
        rgb2yuv_coeff_reg2: 0,
        rgb2yuv_coeff_reg3: 0,
        rgb2yuv_coeff_reg4: 0,
        rgb2yuv_coeff_reg5: 0,
        rgb2yuv_off0: 0,
        rgb2yuv_off1: 0,
        rgb2yuv_off2: 0,
    };
    Core3Config {
        dm_reg3: reg,
        core3_op_mode: Core3OpMode::IptTunnelRgb8 as i32,
        core3_diag_ctrl: CORE3_DIAG_NONE,
        core3_bypass_omap: true,
        dovi_ll_enable: false,
    }
}

/// Synthesizes the TV-LED output IPT DM metadata payload (`GenerateOutputMd`),
/// matching `dovi_build_output_dm` in `src/dovi_ctrl.c`.
pub fn build_output_dm(in_dm: Option<&DmData>, out_dm: &mut DmData) {
    match in_dm {
        Some(src) => {
            *out_dm = *src;
            if out_dm.num_ext_blocks > MAX_EXT_BLOCKS as u32 {
                out_dm.num_ext_blocks = MAX_EXT_BLOCKS as u32;
            }
        }
        None => {
            *out_dm = DmData {
                source_min_pq: 0,
                source_max_pq: 3079,
                source_diagonal: 42,
                ..DmData::default()
            };
        }
    }

    out_dm.signal_eotf = 0xffff;
    out_dm.signal_eotf_param0 = 0;
    out_dm.signal_eotf_param1 = 0;
    out_dm.signal_eotf_param2 = 0;
    out_dm.signal_bit_depth = 12;
    out_dm.signal_color_space = ColorSpace::Ipt as u8;
    out_dm.signal_chroma_format = 1; // 4:2:2 for 12-bit HDMI RGB8 tunnel (CORE3_MD_REG3_016 = 0x00010102)
    out_dm.signal_full_range_flag = 1;
    out_dm.ycc_to_rgb_coef = K_OUT_DM_IPT_TO_LMS_Q13;
    out_dm.ycc_to_rgb_offset = [0x0000_0000, 0x0800_0000, 0x0800_0000];
    out_dm.rgb_to_lms_coef = K_OUT_DM_CT002_INV_Q14;

    let n = (out_dm.num_ext_blocks as usize).min(MAX_EXT_BLOCKS);
    let mut l1_idx: Option<usize> = None;
    let mut has_l254 = false;
    for i in 0..n {
        if out_dm.ext_blocks[i].level == 1 && l1_idx.is_none() {
            l1_idx = Some(i);
        }
        if out_dm.ext_blocks[i].level == 254 {
            has_l254 = true;
        }
    }

    if let Some(idx) = l1_idx {
        if idx > 0 {
            out_dm.ext_blocks[0..=idx].rotate_right(1);
        }
    } else if (out_dm.num_ext_blocks as usize) < MAX_EXT_BLOCKS {
        // Synthesize a leading L1 block (len=6: min_pq, max_pq, avg_pq) when
        // input metadata carries none, matching GenerateOutputMd (0x7d70..0x7e8c);
        // exact avg_pq source is inferred.
        let min_pq = out_dm.source_min_pq;
        let max_pq = out_dm.source_max_pq;
        let avg_pq = (((min_pq as u32) + (max_pq as u32)) / 2) as u16;
        let count = out_dm.num_ext_blocks as usize;
        if count > 0 {
            out_dm.ext_blocks.copy_within(0..count, 1);
        }
        out_dm.num_ext_blocks += 1;
        let mut l1 = DmExtBlock {
            length: 6,
            level: 1,
            payload: [0; MAX_EXT_PAYLOAD],
        };
        l1.payload[0] = (min_pq >> 8) as u8;
        l1.payload[1] = (min_pq & 0xff) as u8;
        l1.payload[2] = (max_pq >> 8) as u8;
        l1.payload[3] = (max_pq & 0xff) as u8;
        l1.payload[4] = (avg_pq >> 8) as u8;
        l1.payload[5] = (avg_pq & 0xff) as u8;
        out_dm.ext_blocks[0] = l1;
    }

    if !has_l254 && (out_dm.num_ext_blocks as usize) < MAX_EXT_BLOCKS {
        let idx = out_dm.num_ext_blocks as usize;
        let mut blk = DmExtBlock {
            length: 2,
            level: 254,
            payload: [0; MAX_EXT_PAYLOAD],
        };
        blk.payload[0] = 0x00; // dm_mode = 0
        blk.payload[1] = 0x02; // dm_version_index = 2
        out_dm.ext_blocks[idx] = blk;
        out_dm.num_ext_blocks += 1;
    }
}

/// Packs a serialized DM byte sequence into Core 3 HDMI metadata words (`md_reg3`),
/// matching `dovi_pack_md_core3` in `src/dovi_ctrl.c`.
pub fn pack_md_core3(dm_bytes: &[u8], md_reg: &mut MdRegIpcore3) -> Result<(), Error> {
    md_reg.raw_metadata = [0; 512];
    md_reg.size = 0;

    if dm_bytes.is_empty() {
        return Ok(());
    }
    if dm_bytes.len() > 509 {
        return Err(Error::Overflow);
    }

    md_reg.raw_metadata[0] = ((dm_bytes.len() as u32) << 8) | (dm_bytes[0] as u32);

    let rem = dm_bytes.len() - 1;
    let words = (rem + 3) / 4;
    for w in 0..words {
        let mut word = 0u32;
        for b in 0..4 {
            let idx = 1 + w * 4 + b;
            if idx < dm_bytes.len() {
                word |= (dm_bytes[idx] as u32) << (8 * b);
            }
        }
        md_reg.raw_metadata[1 + w] = word;
    }
    md_reg.size = (words + 1) as u32;
    Ok(())
}

/// Derives G12B VPP GBR->YUV Q12 post-matrix registers from `dm_reg3.rgb2yuv_*`
/// for LLDV YUV422 (matching `amcsc.c` `enable_rgb_to_yuv_matrix_for_dvll`).
pub fn compute_vpp_gbr_post_matrix(dm_reg3: &DmRegIpcore3) -> VppPostMatrix {
    let raw = [
        (dm_reg3.rgb2yuv_coeff_reg1 & 0xffff) as u16 as i16 as i32,
        ((dm_reg3.rgb2yuv_coeff_reg1 >> 16) & 0xffff) as u16 as i16 as i32,
        (dm_reg3.rgb2yuv_coeff_reg2 & 0xffff) as u16 as i16 as i32,
        ((dm_reg3.rgb2yuv_coeff_reg2 >> 16) & 0xffff) as u16 as i16 as i32,
        (dm_reg3.rgb2yuv_coeff_reg3 & 0xffff) as u16 as i16 as i32,
        ((dm_reg3.rgb2yuv_coeff_reg3 >> 16) & 0xffff) as u16 as i16 as i32,
        (dm_reg3.rgb2yuv_coeff_reg4 & 0xffff) as u16 as i16 as i32,
        ((dm_reg3.rgb2yuv_coeff_reg4 >> 16) & 0xffff) as u16 as i16 as i32,
        (dm_reg3.rgb2yuv_coeff_reg5 & 0xffff) as u16 as i16 as i32,
    ];
    let scale = (dm_reg3.rgb2yuv_coeff_reg5 >> 16) & 0x0f;

    let mut m = [0i32; 9];
    if scale > 12 {
        let shift = (scale - 12).min(15);
        let round = 1i32 << (shift - 1);
        for i in 0..9 {
            m[i] = (raw[i] + round) >> shift;
        }
    } else {
        let lshift = 12 - scale;
        for i in 0..9 {
            m[i] = raw[i].wrapping_shl(lshift);
        }
    }

    // Core 3 DIAG_CTRL=0x20 outputs (G, B, R) on VPP (ch0, ch1, ch2).
    let c00 = m[1];
    let c01 = m[2];
    let c02 = (c00.wrapping_add(c01).wrapping_add(m[0]) & !1)
        .wrapping_sub(c00)
        .wrapping_sub(c01);

    let c10 = m[4];
    let c11 = m[5];
    let c12 = c10.wrapping_neg().wrapping_sub(c11);

    let c20 = m[7];
    let c21 = m[8];
    let c22 = c20.wrapping_neg().wrapping_sub(c21);

    let sum0 = c00.wrapping_add(c01).wrapping_add(c02);
    let off0 = (dm_reg3.rgb2yuv_off0 as i32).wrapping_sub(0x1000i32.wrapping_sub(sum0) >> 1);

    let p13 = |v: i32| -> u32 { (v as u32) & 0x1fff };
    let p12 = |v: i32| -> u32 { (v as u32) & 0x0fff };

    VppPostMatrix {
        coef00_01: (p13(c00) << 16) | p13(c01),
        coef02_10: (p13(c02) << 16) | p13(c10),
        coef11_12: (p13(c11) << 16) | p13(c12),
        coef20_21: (p13(c20) << 16) | p13(c21),
        coef22: p13(c22),
        offset0_1: p12(off0) << 16,
        offset2: 0,
        pre_offset0_1: 0,
        pre_offset2: 0,
        clip_bits: 0x0000_0040, // VPP_MATRIX_CLIP (0x1dde on G12B) bits [7:5] = 2 (>>12)
    }
}

#[inline]
const fn pack_fixed_30(int_part: i32, frac_part: u32, denom: u32) -> u32 {
    let val = ((int_part as i64 as u64).wrapping_shl(denom)) | (frac_part as u64);
    (val & 0x3fff_ffff) as u32
}

#[inline]
const fn pack_fixed_24(int_part: i32, frac_part: u32, denom: u32) -> u32 {
    let val = ((int_part as i64 as u64).wrapping_shl(denom)) | (frac_part as u64);
    (val & 0x00ff_ffff) as u32
}

#[inline]
const fn pack_fixed_40(int_part: i32, frac_part: u32, denom: u32) -> [u32; 2] {
    let val = ((int_part as i64 as u64).wrapping_shl(denom)) | (frac_part as u64);
    [(val & 0xffff_ffff) as u32, ((val >> 32) & 0xff) as u32]
}

/// Converts a parsed RPU into the exact 1,800-byte composer config ABI struct,
/// matching `dovi_rpu_to_comp_cfg` in `src/dovi_rpu.c`.
pub fn rpu_to_comp_cfg(rpu: &RpuParsed, cfg: &mut RpuExtConfigFixptMain) -> Result<(), Error> {
    if !rpu.has_mapping {
        return Err(Error::InvalidArgs);
    }

    *cfg = RpuExtConfigFixptMain::default();

    let hdr = &rpu.header;
    let m = &rpu.mapping;

    cfg.rpu_vdr_bit_depth = (hdr.vdr_bit_depth_minus8 as u32) + 8;
    cfg.rpu_bl_bit_depth = (hdr.bl_bit_depth_minus8 as u32) + 8;
    cfg.rpu_el_bit_depth = (hdr.el_bit_depth_minus8 as u32) + 8;
    cfg.coefficient_log2_denom = hdr.coefficient_log2_denom;

    for cmp in 0..3 {
        let mut np = m.num_pivots[cmp];
        if m.mapping_idc[cmp] == 0 && np <= 1 {
            np = 2;
        }
        if np as usize > MAX_PIVOTS {
            return Err(Error::OutOfRange);
        }

        cfg.num_pivots[cmp] = np;
        cfg.mapping_idc[cmp] = m.mapping_idc[cmp];

        for p in 0..(np as usize) {
            cfg.pivot_value[cmp][p] = m.pred_pivot_value[cmp][p];
        }

        if m.mapping_idc[cmp] == 0 {
            let pieces = if np > 0 { (np - 1) as usize } else { 0 };
            for pi in 0..pieces.min(MAX_POLY_PIECES) {
                cfg.poly_order[cmp][pi] = m.poly_order[cmp][pi];
                for k in 0..3 {
                    cfg.poly_coef_int[cmp][pi][k] = m.poly_coef_int[cmp][pi][k];
                    cfg.poly_coef[cmp][pi][k] = m.poly_coef[cmp][pi][k];
                }
            }
        } else if m.mapping_idc[cmp] == 1 && cmp > 0 {
            let uv = cmp - 1;
            cfg.mmr_order[uv] = m.mmr_order[uv];
            for k in 0..MAX_MMR_COEFFS {
                cfg.mmr_coef_int[uv][k] = m.mmr_coef_int[uv][k];
                cfg.mmr_coef[uv][k] = m.mmr_coef[uv][k];
            }
        }
    }

    cfg.nlq_method_idc = m.nlq_method_idc as u8;
    cfg.disable_residual_flag = if hdr.disable_residual_flag { 1 } else { 0 };
    cfg.el_spatial_resampling_filter_flag = if hdr.el_spatial_resampling_filter_flag { 1 } else { 0 };
    cfg.bl_video_full_range_flag = if hdr.bl_video_full_range_flag { 1 } else { 0 };

    if !hdr.disable_residual_flag {
        for cmp in 0..3 {
            cfg.nlq_offset[cmp] = m.nlq_offset[cmp];
            // Exact order in ABI: [0]=slope, [1]=vdr_in_max, [2]=threshold
            cfg.nlq_coeff_int[cmp][0] = m.linear_deadzone_slope_int[cmp];
            cfg.nlq_coeff[cmp][0] = m.linear_deadzone_slope[cmp];
            cfg.nlq_coeff_int[cmp][1] = m.vdr_in_max_int[cmp];
            cfg.nlq_coeff[cmp][1] = m.vdr_in_max[cmp];
            cfg.nlq_coeff_int[cmp][2] = m.linear_deadzone_threshold_int[cmp];
            cfg.nlq_coeff[cmp][2] = m.linear_deadzone_threshold[cmp];
        }
    }

    cfg.spatial_resampling_filter_flag = if hdr.spatial_resampling_filter_flag { 1 } else { 0 };
    cfg.spatial_resampling_explicit_filter_flag =
        if hdr.chroma_resampling_explicit_filter_flag { 1 } else { 0 };

    Ok(())
}

/// Packs composer config into Core 1 composer hardware registers,
/// matching `dovi_pack_composer_regs` in `src/dovi_ctrl.c`.
pub fn pack_composer_regs(
    in_cfg: &RpuExtConfigFixptMain,
    width: u32,
    height: u32,
    reg: &mut ComposerRegIpcore,
) -> Result<(), Error> {
    let mut cfg = *in_cfg;
    let denom = cfg.coefficient_log2_denom;
    if denom > 23 {
        return Err(Error::OutOfRange);
    }

    // Hardware composer holds at most 9 Y pivots (8 pieces) and 5 U/V pivots (4 pieces)
    if cfg.num_pivots[0] > 9 {
        cfg.num_pivots[0] = 9;
    }
    if cfg.num_pivots[1] > 5 {
        cfg.num_pivots[1] = 5;
    }
    if cfg.num_pivots[2] > 5 {
        cfg.num_pivots[2] = 5;
    }

    // Promote 8-bit BL to 10-bit (pivots <<= 2, last pivot += 3)
    if cfg.rpu_bl_bit_depth == 8 {
        cfg.rpu_bl_bit_depth = 10;
        for c in 0..3 {
            let np = cfg.num_pivots[c] as usize;
            if np == 0 || np > 9 {
                return Err(Error::OutOfRange);
            }
            for p in 0..np {
                cfg.pivot_value[c][p] = cfg.pivot_value[c][p].wrapping_shl(2);
            }
            cfg.pivot_value[c][np - 1] = cfg.pivot_value[c][np - 1].wrapping_add(3);
        }
    }

    // Promote 8-bit EL to 10-bit (nlq_offset <<= 2, arithmetic slope >>= 2)
    if cfg.rpu_el_bit_depth == 8 {
        cfg.rpu_el_bit_depth = 10;
        let frac_mask = (1u64 << denom) - 1;
        for c in 0..3 {
            cfg.nlq_offset[c] = cfg.nlq_offset[c].wrapping_shl(2);
            let raw = ((cfg.nlq_coeff_int[c][0] as i64 as u64).wrapping_shl(denom))
                | ((cfg.nlq_coeff[c][0] as u64) & frac_mask);
            let shifted = ((raw as i64) >> 2) as u64;
            let i_part = ((shifted as i64) >> denom) as i32;
            cfg.nlq_coeff_int[c][0] = i_part;
            cfg.nlq_coeff[c][0] = (shifted & frac_mask) as u32;
        }
    }

    *reg = ComposerRegIpcore::default();
    reg.composer_mode = 0;
    reg.vdr_resolution = (width & 0x1fff) | ((height & 0x1fff) << 13);
    reg.bit_depth = (cfg.rpu_bl_bit_depth & 0xf)
        | ((cfg.rpu_el_bit_depth & 0xf) << 4)
        | ((cfg.rpu_vdr_bit_depth & 0xf) << 8);
    reg.coefficient_log2_denominator = denom;

    // Y component
    reg.bl_num_pivots_y = cfg.num_pivots[0];
    for i in 0..4 {
        reg.bl_pivot[i] =
            (cfg.pivot_value[0][2 * i] & 0x3ff) | ((cfg.pivot_value[0][2 * i + 1] & 0x3ff) << 10);
    }
    reg.bl_pivot[4] = cfg.pivot_value[0][8] & 0x3ff;

    let mut y_order = 0u32;
    for pi in 0..8 {
        y_order |= (cfg.poly_order[0][pi] & 0x3) << (2 * pi);
        for k in 0..3 {
            reg.bl_coefficient_y[pi][k] =
                pack_fixed_30(cfg.poly_coef_int[0][pi][k], cfg.poly_coef[0][pi][k], denom);
        }
    }
    reg.bl_order = y_order;

    // U component
    reg.mapping_idc_u = cfg.mapping_idc[1];
    reg.bl_num_pivots_u = cfg.num_pivots[1];
    for i in 0..2 {
        reg.bl_pivot_u[i] =
            (cfg.pivot_value[1][2 * i] & 0x3ff) | ((cfg.pivot_value[1][2 * i + 1] & 0x3ff) << 10);
    }
    reg.bl_pivot_u[2] = cfg.pivot_value[1][4] & 0x3ff;

    let mut u_order = 0u32;
    for pi in 0..4 {
        u_order |= (cfg.poly_order[1][pi] & 0x3) << (2 * pi);
        for k in 0..3 {
            reg.bl_coefficient_u[pi][k] =
                pack_fixed_30(cfg.poly_coef_int[1][pi][k], cfg.poly_coef[1][pi][k], denom);
        }
    }
    reg.bl_order_u = u_order;
    reg.mmr_order_u = cfg.mmr_order[0];
    for k in 0..22 {
        reg.mmr_coefficient_u[k] = pack_fixed_40(cfg.mmr_coef_int[0][k], cfg.mmr_coef[0][k], denom);
    }

    // V component
    reg.mapping_idc_v = cfg.mapping_idc[2];
    reg.bl_num_pivots_v = cfg.num_pivots[2];
    for i in 0..2 {
        reg.bl_pivot_v[i] =
            (cfg.pivot_value[2][2 * i] & 0x3ff) | ((cfg.pivot_value[2][2 * i + 1] & 0x3ff) << 10);
    }
    reg.bl_pivot_v[2] = cfg.pivot_value[2][4] & 0x3ff;

    let mut v_order = 0u32;
    for pi in 0..4 {
        v_order |= (cfg.poly_order[2][pi] & 0x3) << (2 * pi);
        for k in 0..3 {
            reg.bl_coefficient_v[pi][k] =
                pack_fixed_30(cfg.poly_coef_int[2][pi][k], cfg.poly_coef[2][pi][k], denom);
        }
    }
    reg.bl_order_v = v_order;
    reg.mmr_order_v = cfg.mmr_order[1];
    for k in 0..22 {
        reg.mmr_coefficient_v[k] = pack_fixed_40(cfg.mmr_coef_int[1][k], cfg.mmr_coef[1][k], denom);
    }

    // EL NLQ registers
    if cfg.disable_residual_flag == 0 {
        reg.el_nlq_offset_y = cfg.nlq_offset[0];
        reg.el_nlq_offset_u = cfg.nlq_offset[1];
        reg.el_nlq_off_v = cfg.nlq_offset[2];
        for k in 0..3 {
            reg.el_coefficient_y[k] = pack_fixed_24(cfg.nlq_coeff_int[0][k], cfg.nlq_coeff[0][k], denom);
            reg.el_coefficient_u[k] = pack_fixed_24(cfg.nlq_coeff_int[1][k], cfg.nlq_coeff[1][k], denom);
            reg.el_coefficient_v[k] = pack_fixed_24(cfg.nlq_coeff_int[2][k], cfg.nlq_coeff[2][k], denom);
        }
    }

    Ok(())
}

/// Synthesizes Core 1 composer registers from a parsed RPU, forcing
/// `disable_residual_flag = 1` when `el_enabled == false` so Core 1A EL NLQ
/// offsets and coefficients are zeroed when VD2 EL is inactive (matching
/// `dovi_control_path` in `src/dovi_ctrl.c`). Returns `el_active`.
pub fn synthesize_composer(
    rpu: &RpuParsed,
    width: u32,
    height: u32,
    el_enabled: bool,
    reg: &mut ComposerRegIpcore,
) -> Result<bool, Error> {
    let mut comp_cfg = RpuExtConfigFixptMain::default();
    rpu_to_comp_cfg(rpu, &mut comp_cfg)?;
    if !el_enabled {
        comp_cfg.disable_residual_flag = 1;
    }
    pack_composer_regs(&comp_cfg, width, height, reg)?;
    Ok(el_enabled && comp_cfg.disable_residual_flag == 0)
}
