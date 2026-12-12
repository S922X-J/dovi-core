// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! C-ABI FFI shims allowing C callers and Python `ctypes` differential tests
//! to invoke `dovi-core` directly against `libdovi_clean`.

use core::slice;

use crate::bitstream::strip_emulation;
use crate::crc32::crc32_mpeg2;
use crate::ctrl::{
    build_hdr10_infoframe, build_output_dm, compute_vpp_gbr_post_matrix, pack_composer_regs,
    pack_md_core3, rpu_to_comp_cfg, synthesize_composer, synthesize_core3,
    synthesize_core3_tv_led_bypass, synthesize_dm_reg1, synthesize_dm_reg2, ComposerRegIpcore,
    Core3Config, DmRegIpcore1, DmRegIpcore2, DmRegIpcore3, Hdr10InfoFrame, Hdr10Param,
    MdRegIpcore3, RpuExtConfigFixptMain, SignalFormat, VppPostMatrix,
};
use crate::hdr10plus::{
    hdr10plus_to_rpu, pack_vsif27, parse_t35, parse_vsif27, Hdr10PlusCtx, Hdr10PlusMd, VSIF27_LEN,
};
use crate::rpu::{dm_to_bytes, parse_rpu, DmData, ParseOptions, RpuParsed};
use crate::tm_lut::{
    fill_g2l_lut, fill_identity_lut, fill_tm_lut_ext, l_to_pq12, pq12_to_l, DmLut, G2lMode,
    TrimParams,
};
use crate::vsvdb::{build_vsif, parse_vsvdb, vsem_pack, vsem_unpack, VsifParam, VsvdbInfo};

/// Compact C-ABI summary returned by `dovi_rs_parse_rpu_summary`.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct RpuSummary {
    pub rpu_type: u8,
    pub vdr_rpu_profile: u8,
    pub vdr_rpu_level: u8,
    pub bl_bit_depth_minus8: u8,
    pub el_bit_depth_minus8: u8,
    pub vdr_bit_depth_minus8: u8,
    pub disable_residual_flag: u8,
    pub mel_detected: u8,
    pub has_mapping: u8,
    pub has_dm: u8,
    pub crc32_valid: u8,
    pub signal_color_space: u8,
    pub rpu_format: u16,
    pub source_min_pq: u16,
    pub source_max_pq: u16,
    pub num_ext_blocks: u32,
    pub crc32_stored: u32,
    pub crc32_computed: u32,
    pub dm_bytes_len: u32,
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_crc32(data: *const u8, len: usize, seed: u32) -> u32 {
    if data.is_null() {
        return if len == 0 { !seed } else { 0 };
    }
    let slice = slice::from_raw_parts(data, len);
    crc32_mpeg2(slice, seed)
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_strip_emulation(
    src: *const u8,
    src_len: usize,
    dst: *mut u8,
    dst_cap: usize,
) -> i32 {
    if src.is_null() || dst.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let src_s = slice::from_raw_parts(src, src_len);
    let dst_s = slice::from_raw_parts_mut(dst, dst_cap);
    match strip_emulation(src_s, dst_s) {
        Ok(n) => n as i32,
        Err(e) => e.to_errno(),
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_parse_rpu_summary(
    buf: *const u8,
    len: usize,
    options: u32,
    out_summary: *mut RpuSummary,
    dm_out: *mut u8,
    dm_cap: usize,
) -> i32 {
    if buf.is_null() || out_summary.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let input = slice::from_raw_parts(buf, len);
    let parsed = match parse_rpu(input, ParseOptions::from_bits(options)) {
        Ok(p) => p,
        Err(e) => return e.to_errno(),
    };

    let mut dm_len = 0u32;
    if parsed.has_dm && !dm_out.is_null() && dm_cap > 0 {
        let dm_buf = slice::from_raw_parts_mut(dm_out, dm_cap);
        match dm_to_bytes(&parsed.dm, dm_buf) {
            Ok(n) => dm_len = n as u32,
            Err(e) => return e.to_errno(),
        }
    }

    *out_summary = RpuSummary {
        rpu_type: parsed.header.rpu_type,
        vdr_rpu_profile: parsed.header.vdr_rpu_profile,
        vdr_rpu_level: parsed.header.vdr_rpu_level,
        bl_bit_depth_minus8: parsed.header.bl_bit_depth_minus8,
        el_bit_depth_minus8: parsed.header.el_bit_depth_minus8,
        vdr_bit_depth_minus8: parsed.header.vdr_bit_depth_minus8,
        disable_residual_flag: parsed.header.disable_residual_flag as u8,
        mel_detected: parsed.mel_detected as u8,
        has_mapping: parsed.has_mapping as u8,
        has_dm: parsed.has_dm as u8,
        crc32_valid: parsed.crc32_valid as u8,
        signal_color_space: parsed.dm.signal_color_space,
        rpu_format: parsed.header.rpu_format,
        source_min_pq: parsed.dm.source_min_pq,
        source_max_pq: parsed.dm.source_max_pq,
        num_ext_blocks: parsed.dm.num_ext_blocks,
        crc32_stored: parsed.crc32_stored,
        crc32_computed: parsed.crc32_computed,
        dm_bytes_len: dm_len,
    };
    0
}

#[no_mangle]
pub extern "C" fn dovi_rs_pq12_to_l(pq12: u16) -> u32 {
    pq12_to_l(pq12)
}

#[no_mangle]
pub extern "C" fn dovi_rs_l_to_pq12(lum_q18: u32) -> u16 {
    l_to_pq12(lum_q18)
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_parse_vsvdb(
    buf: *const u8,
    len: usize,
    out: *mut VsvdbInfo,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    *out = VsvdbInfo::default();
    if buf.is_null() {
        return -1;
    }
    let slice = slice::from_raw_parts(buf, len);
    match parse_vsvdb(slice) {
        Ok(v) => {
            *out = v;
            0
        }
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_build_vsif(
    vsvdb: *const VsvdbInfo,
    param: *const VsifParam,
    out: *mut u8,
    out_cap: usize,
) -> i32 {
    if param.is_null() || out.is_null() {
        return -1;
    }
    let v = if vsvdb.is_null() { None } else { Some(&*vsvdb) };
    let dst = slice::from_raw_parts_mut(out, out_cap);
    match build_vsif(v, &*param, dst) {
        Ok(n) => n as i32,
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_fill_tm_lut_ext(
    trim: *const TrimParams,
    tgt_min_pq: u16,
    tgt_max_pq: u16,
    lut: *mut DmLut,
) {
    if trim.is_null() || lut.is_null() {
        return;
    }
    fill_tm_lut_ext(&*trim, tgt_min_pq, tgt_max_pq, &mut *lut);
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_fill_g2l_lut(mode: u32, g_2_l: *mut u32) {
    if g_2_l.is_null() {
        return;
    }
    let m = match mode {
        1 => G2lMode::SdrBt1886,
        2 => G2lMode::Hlg1000,
        _ => G2lMode::None,
    };
    let arr = &mut *(g_2_l as *mut [u32; 256]);
    fill_g2l_lut(m, arr);
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_vsem_pack(
    ds_payload: *const u8,
    ds_len: usize,
    emp_out: *mut u8,
    emp_cap: usize,
) -> i32 {
    if ds_payload.is_null() || emp_out.is_null() {
        return -1;
    }
    let src = slice::from_raw_parts(ds_payload, ds_len);
    let dst = slice::from_raw_parts_mut(emp_out, emp_cap);
    match vsem_pack(src, dst) {
        Ok(n) => n as i32,
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_vsem_unpack(
    emp_in: *const u8,
    emp_len: usize,
    ds_out: *mut u8,
    ds_cap: usize,
) -> i32 {
    if emp_in.is_null() || ds_out.is_null() {
        return -1;
    }
    let src = slice::from_raw_parts(emp_in, emp_len);
    let dst = slice::from_raw_parts_mut(ds_out, ds_cap);
    match vsem_unpack(src, dst) {
        Ok(n) => n as i32,
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_fill_identity_lut(lut: *mut DmLut) {
    if lut.is_null() {
        return;
    }
    fill_identity_lut(&mut *lut);
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_dm_reg1(
    dm: *const DmData,
    src_format: i32,
    out: *mut DmRegIpcore1,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    let d = if dm.is_null() { None } else { Some(&*dm) };
    *out = synthesize_dm_reg1(d, SignalFormat::from_i32(src_format));
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_dm_reg2(
    osd_width: u32,
    osd_height: u32,
    out: *mut DmRegIpcore2,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    *out = synthesize_dm_reg2(osd_width, osd_height);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_core3(
    dst_format: i32,
    use_ll_flag: bool,
    ll_rgb_desired: bool,
    out: *mut Core3Config,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    *out = synthesize_core3(SignalFormat::from_i32(dst_format), use_ll_flag, ll_rgb_desired, None);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_core3_vsvdb(
    dst_format: i32,
    use_ll_flag: bool,
    ll_rgb_desired: bool,
    vsvdb: *const VsvdbInfo,
    out: *mut Core3Config,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    let v = if vsvdb.is_null() { None } else { Some(&*vsvdb) };
    *out = synthesize_core3(SignalFormat::from_i32(dst_format), use_ll_flag, ll_rgb_desired, v);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_build_hdr10_infoframe(
    dm: *const DmData,
    hdr10_in: *const Hdr10Param,
    out: *mut Hdr10InfoFrame,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    let d = if dm.is_null() { None } else { Some(&*dm) };
    let h = if hdr10_in.is_null() { None } else { Some(&*hdr10_in) };
    build_hdr10_infoframe(d, h, &mut *out);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_core3_tv_led_bypass(out: *mut Core3Config) -> i32 {
    if out.is_null() {
        return -1;
    }
    *out = synthesize_core3_tv_led_bypass();
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_build_output_dm(
    in_dm: *const DmData,
    out_dm: *mut DmData,
) -> i32 {
    if out_dm.is_null() {
        return -1;
    }
    let src = if in_dm.is_null() { None } else { Some(&*in_dm) };
    build_output_dm(src, &mut *out_dm);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_dm_to_bytes(
    dm: *const DmData,
    out: *mut u8,
    out_cap: usize,
) -> i32 {
    if dm.is_null() || out.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let dst = slice::from_raw_parts_mut(out, out_cap);
    match dm_to_bytes(&*dm, dst) {
        Ok(n) => n as i32,
        Err(e) => e.to_errno(),
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_pack_md_core3(
    dm_bytes: *const u8,
    dm_len: usize,
    out: *mut MdRegIpcore3,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    let src = if dm_bytes.is_null() || dm_len == 0 {
        &[]
    } else {
        slice::from_raw_parts(dm_bytes, dm_len)
    };
    match pack_md_core3(src, &mut *out) {
        Ok(()) => 0,
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_vpp_gbr_post_matrix(
    dm_reg3: *const DmRegIpcore3,
    out: *mut VppPostMatrix,
) -> i32 {
    if dm_reg3.is_null() || out.is_null() {
        return -1;
    }
    *out = compute_vpp_gbr_post_matrix(&*dm_reg3);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_rpu_to_comp_cfg(
    rpu: *const RpuParsed,
    cfg: *mut RpuExtConfigFixptMain,
) -> i32 {
    if rpu.is_null() || cfg.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    match rpu_to_comp_cfg(&*rpu, &mut *cfg) {
        Ok(()) => 0,
        Err(e) => e.to_errno(),
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_pack_composer_regs(
    cfg: *const RpuExtConfigFixptMain,
    width: u32,
    height: u32,
    reg: *mut ComposerRegIpcore,
) -> i32 {
    if cfg.is_null() || reg.is_null() {
        return -1;
    }
    match pack_composer_regs(&*cfg, width, height, &mut *reg) {
        Ok(()) => 0,
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_synthesize_composer(
    rpu: *const RpuParsed,
    width: u32,
    height: u32,
    el_enabled: bool,
    reg: *mut ComposerRegIpcore,
    out_el_active: *mut bool,
) -> i32 {
    if rpu.is_null() || reg.is_null() {
        return -1;
    }
    match synthesize_composer(&*rpu, width, height, el_enabled, &mut *reg) {
        Ok(el_active) => {
            if !out_el_active.is_null() {
                *out_el_active = el_active;
            }
            0
        }
        Err(_) => -1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_hdr10plus_ctx_init(ctx: *mut Hdr10PlusCtx) {
    if !ctx.is_null() {
        (*ctx).reset();
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_hdr10plus_parse_t35(
    buf: *const u8,
    len: usize,
    out: *mut Hdr10PlusMd,
) -> i32 {
    if buf.is_null() || out.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let slice = slice::from_raw_parts(buf, len);
    match parse_t35(slice) {
        Ok(md) => {
            *out = md;
            0
        }
        Err(e) => e.to_errno(),
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_hdr10plus_parse_vsif27(
    buf: *const u8,
    out: *mut Hdr10PlusMd,
) -> i32 {
    if buf.is_null() || out.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let slice = slice::from_raw_parts(buf, VSIF27_LEN);
    match parse_vsif27(slice) {
        Ok(md) => {
            *out = md;
            0
        }
        Err(e) => e.to_errno(),
    }
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_hdr10plus_pack_vsif27(
    md: *const Hdr10PlusMd,
    out: *mut u8,
) -> i32 {
    if md.is_null() || out.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let dst = &mut *(out as *mut [u8; VSIF27_LEN]);
    pack_vsif27(&*md, dst);
    0
}

#[no_mangle]
pub unsafe extern "C" fn dovi_rs_hdr10plus_to_rpu(
    ctx: *mut Hdr10PlusCtx,
    md: *const Hdr10PlusMd,
    out: *mut u8,
    out_cap: usize,
) -> i32 {
    if md.is_null() || out.is_null() {
        return crate::Error::InvalidArgs.to_errno();
    }
    let ctx_opt = if ctx.is_null() { None } else { Some(&mut *ctx) };
    let dst = slice::from_raw_parts_mut(out, out_cap);
    match hdr10plus_to_rpu(ctx_opt, &*md, dst) {
        Ok(n) => n as i32,
        Err(e) => e.to_errno(),
    }
}
