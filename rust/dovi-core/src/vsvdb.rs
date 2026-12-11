// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! EDID VSVDB (v0/v1/v2) parser, CTA-861 Dolby/HDMI 1.4b VSIF builder,
//! and HDMI 2.1 Dolby Vision VSEM (31-byte EMP) packer/unpacker.

#![forbid(unsafe_code)]

use crate::crc32::crc32_mpeg2;
use crate::tm_lut::l_to_pq12;
use crate::Error;

/// D65 white point in Q26 `(0.3127, 0.3290)`.
pub const D65_WX_Q26: i32 = 0x0140_346e;
pub const D65_WY_Q26: i32 = 0x0150_e560;

/// Rec.2020 default primaries in Q26.
pub const BT2020_RX_Q26: i32 = 0x02d4_fdf4;
pub const BT2020_RY_Q26: i32 = 0x012b_020c;
pub const BT2020_GX_Q26: i32 = 0x00ae_147b;
pub const BT2020_GY_Q26: i32 = 0x0330_20c5;
pub const BT2020_BX_Q26: i32 = 0x0086_24dd;
pub const BT2020_BY_Q26: i32 = 0x002f_1a9f;

/// Parsed EDID Dolby Vision Vendor-Specific Video Data Block (VSVDB).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct VsvdbInfo {
    pub valid: bool,
    pub version: u8,
    pub length: u8,
    pub dm_version: u8,
    pub v2_interface: u8,
    pub supports_10b_12b_444: u8,
    pub supports_2160p60: bool,
    pub supports_yuv422_12bit: bool,
    pub supports_global_dimming: bool,
    pub supports_backlight_ctrl: bool,
    pub low_latency: bool,
    pub std_mode: bool,
    pub t_min_pq: u16,
    pub t_max_pq: u16,
    pub rx: i32,
    pub ry: i32,
    pub gx: i32,
    pub gy: i32,
    pub bx: i32,
    pub by: i32,
    pub wx: i32,
    pub wy: i32,
}

impl Default for VsvdbInfo {
    fn default() -> Self {
        Self {
            valid: false,
            version: 0,
            length: 0,
            dm_version: 0,
            v2_interface: 0,
            supports_10b_12b_444: 0,
            supports_2160p60: false,
            supports_yuv422_12bit: false,
            supports_global_dimming: false,
            supports_backlight_ctrl: false,
            low_latency: false,
            std_mode: false,
            t_min_pq: 0,
            t_max_pq: 3079,
            rx: BT2020_RX_Q26,
            ry: BT2020_RY_Q26,
            gx: BT2020_GX_Q26,
            gy: BT2020_GY_Q26,
            bx: BT2020_BX_Q26,
            by: BT2020_BY_Q26,
            wx: D65_WX_Q26,
            wy: D65_WY_Q26,
        }
    }
}

#[inline]
fn q26_from_f(num: i64, den: i64) -> i32 {
    (((num << 26) + den / 2) / den) as i32
}

/// Parses an EDID Dolby Vision VSVDB (v0 22B, v1 12B/15B, v2 12B).
pub fn parse_vsvdb(buf: &[u8]) -> Result<VsvdbInfo, Error> {
    if buf.len() < 12 {
        return Err(Error::InvalidArgs);
    }
    if (buf[0] & 0xe0) != 0xe0 {
        return Err(Error::Framing);
    }
    let blk_len = ((buf[0] & 0x1f) + 1) as usize;
    if blk_len > buf.len() || blk_len < 12 {
        return Err(Error::Truncated);
    }
    if buf[1] != 0x01 || buf[2] != 0x46 || buf[3] != 0xd0 || buf[4] != 0x00 {
        return Err(Error::Framing);
    }

    let mut out = VsvdbInfo::default();
    out.valid = true;
    out.length = blk_len as u8;
    out.version = (buf[5] >> 5) & 0x07;

    let dm_raw = (buf[5] >> 2) & 0x07;
    out.dm_version = match dm_raw {
        0 => 2,
        1 => 3,
        _ => 4,
    };
    out.supports_2160p60 = (buf[5] & 0x01) != 0;

    if out.version == 2 && blk_len >= 12 {
        out.supports_2160p60 = true;
        out.supports_yuv422_12bit = (buf[5] & 0x01) != 0;
        out.supports_backlight_ctrl = (buf[5] & 0x02) != 0;
        out.supports_global_dimming = (buf[6] & 0x04) != 0;
        out.v2_interface = buf[7] & 0x03;
        out.supports_10b_12b_444 = ((buf[8] & 0x01) << 1) | (buf[9] & 0x01);
        out.std_mode = out.v2_interface == 2 || out.v2_interface == 3;
        out.low_latency = true;

        out.t_min_pq = (((buf[6] >> 3) & 0x1f) as u16) * 20;
        out.t_max_pq = 2055 + (((buf[7] >> 3) & 0x1f) as u16) * 65;

        out.rx = (((((buf[10] >> 3) & 0x1f) as u32) << 18) | 0x0280_0000) as i32;
        out.ry = (((((buf[11] >> 3) & 0x1f) as u32) << 18) | 0x0100_0000) as i32;
        out.gx = ((((buf[8] >> 1) & 0x7f) as u32) << 18) as i32;
        out.gy = (((((buf[9] >> 1) & 0x7f) as u32) << 18) | 0x0200_0000) as i32;
        out.bx = ((((buf[10] & 0x07) as u32) << 18) | 0x0080_0000) as i32;
        out.by = ((((buf[11] & 0x07) as u32) << 18) | 0x0020_0000) as i32;
        out.wx = D65_WX_Q26;
        out.wy = D65_WY_Q26;
    } else if out.version == 1 && blk_len >= 12 {
        out.supports_2160p60 = (buf[5] & 0x01) != 0;
        out.supports_yuv422_12bit = (buf[5] & 0x01) != 0;
        out.supports_global_dimming = (buf[6] & 0x01) != 0;
        out.std_mode = true;
        out.low_latency = if blk_len == 12 {
            (buf[8] & 0x01) != 0
        } else {
            false
        };

        let tmin_code = ((buf[7] >> 1) & 0x7f) as u32;
        let tmax_code = ((buf[6] >> 1) & 0x7f) as u32;
        let tmax_nits = (100 + tmax_code * 50).min(10_000);
        out.t_max_pq = l_to_pq12(tmax_nits << 18);
        let tmin_q18 = (((tmin_code as u64) * (tmin_code as u64) * (1u64 << 18))
            / (127u64 * 127u64)) as u32;
        out.t_min_pq = l_to_pq12(tmin_q18);

        if blk_len >= 15 {
            out.rx = q26_from_f(buf[9] as i64, 256);
            out.ry = q26_from_f(buf[10] as i64, 256);
            out.gx = q26_from_f(buf[11] as i64, 256);
            out.gy = q26_from_f(buf[12] as i64, 256);
            out.bx = q26_from_f(buf[13] as i64, 256);
            out.by = q26_from_f(buf[14] as i64, 256);
        } else {
            let ry_bits = (((buf[11] & 0x07) as u32) << 2)
                | (((buf[10] & 0x01) as u32) << 1)
                | ((buf[9] & 0x01) as u32);
            out.rx = (((((buf[11] >> 3) & 0x1f) as u32) << 18) | 0x0280_0000) as i32;
            out.ry = ((ry_bits << 18) | 0x0100_0000) as i32;
            out.gx = ((((buf[9] >> 1) & 0x7f) as u32) << 18) as i32;
            out.gy = (((((buf[10] >> 1) & 0x7f) as u32) << 18) | 0x0200_0000) as i32;
            out.bx = (((((buf[8] >> 5) & 0x07) as u32) << 18) | 0x0080_0000) as i32;
            out.by = (((((buf[8] >> 2) & 0x07) as u32) << 18) | 0x0020_0000) as i32;
        }
        out.wx = D65_WX_Q26;
        out.wy = D65_WY_Q26;
    } else if out.version == 0 && blk_len >= 22 {
        out.supports_2160p60 = (buf[5] & 0x01) != 0;
        out.supports_yuv422_12bit = (buf[5] & 0x01) != 0;
        out.supports_global_dimming = (buf[5] & 0x04) != 0;
        out.std_mode = true;
        out.low_latency = false;

        out.t_min_pq = (((buf[18] >> 4) as u16) | ((buf[19] as u16) << 4)) as u16;
        out.t_max_pq = (((buf[18] & 0x0f) as u16) | ((buf[20] as u16) << 4)) as u16;

        out.rx = ((((buf[6] >> 4) as u32) << 14) | ((buf[7] as u32) << 18)) as i32;
        out.ry = ((((buf[6] & 0x0f) as u32) << 14) | ((buf[8] as u32) << 18)) as i32;
        out.gx = ((((buf[9] >> 4) as u32) << 14) | ((buf[10] as u32) << 18)) as i32;
        out.gy = ((((buf[9] & 0x0f) as u32) << 14) | ((buf[11] as u32) << 18)) as i32;
        out.bx = ((((buf[12] >> 4) as u32) << 14) | ((buf[13] as u32) << 18)) as i32;
        out.by = ((((buf[12] & 0x0f) as u32) << 14) | ((buf[14] as u32) << 18)) as i32;
        out.wx = ((((buf[15] >> 4) as u32) << 14) | ((buf[16] as u32) << 18)) as i32;
        out.wy = ((((buf[15] & 0x0f) as u32) << 14) | ((buf[17] as u32) << 18)) as i32;
    } else {
        return Err(Error::OutOfRange);
    }

    Ok(out)
}

/// Parameters for building a Dolby Vision or legacy HDMI 1.4b VSIF packet
/// (ABI-identical to `struct dovi_vsif_param` in `include/dovi_abi.h`).
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct VsifParam {
    pub lowlatency: i32,
    pub backlight_ctrl_md_present: i32,
    pub src_dm_version: i32,
    pub eff_tmax_pq: i32,
    pub dolby_vision_signal: i32,
    pub auxi_md_present: i32,
    pub l11_md_present: i32,
    pub auxi_runmode: u8,
    pub auxi_runversion: u8,
    pub auxi_debug0: u8,
    pub content_type: u8,
    pub intended_white_point: u8,
    pub l11_byte2: u8,
    pub l11_byte3: u8,
    pub bt2020_container: i32,
}

/// Builds a 31-byte Dolby OUI VSIF or 28-byte HDMI 1.4b VSIF into `out`.
pub fn build_vsif(
    vsvdb: Option<&VsvdbInfo>,
    param: &VsifParam,
    out: &mut [u8],
) -> Result<usize, Error> {
    let use_dolby_vsif = (param.lowlatency != 0)
        || vsvdb.map_or(false, |v| {
            v.valid && (v.version == 2 || (v.version == 1 && v.length == 12 && v.low_latency))
        });

    let pkt_len = if use_dolby_vsif { 31 } else { 28 };
    if out.len() < pkt_len {
        return Err(Error::Overflow);
    }

    for b in &mut out[..pkt_len] {
        *b = 0;
    }
    out[0] = 0x81; // Vendor-Specific InfoFrame
    out[1] = 0x01; // Version 1

    if use_dolby_vsif {
        out[2] = 0x1b; // Length = 27
        out[4] = 0x46;
        out[5] = 0xd0;
        out[6] = 0x00;

        let mut pb4 = (((param.src_dm_version as u32) & 0x07) << 5) as u8;
        if param.lowlatency != 0 {
            pb4 |= 0x01;
        }
        if param.dolby_vision_signal != 0 {
            pb4 |= 0x02;
        }
        out[7] = pb4;

        let mut pb5 = 0u8;
        if param.backlight_ctrl_md_present != 0 {
            pb5 |= 0x80 | (((param.eff_tmax_pq as u32) >> 8) & 0x0f) as u8;
            out[9] = ((param.eff_tmax_pq as u32) & 0xff) as u8;
        } else {
            out[9] = 0;
        }
        if param.auxi_md_present != 0 {
            pb5 |= 0x40;
        }
        if param.l11_md_present != 0 {
            pb5 |= 0x20;
        }
        out[8] = pb5;

        if param.auxi_md_present != 0 {
            out[10] = param.auxi_runmode;
            out[11] = param.auxi_runversion;
            out[12] = param.auxi_debug0;
        }
        if param.l11_md_present != 0 {
            out[13] = param.content_type;
            out[14] = param.intended_white_point;
            out[15] = param.l11_byte2;
            out[16] = param.l11_byte3;
        }
    } else {
        out[2] = 0x18; // Length = 24
        out[4] = 0x03;
        out[5] = 0x0c;
        out[6] = 0x00;
    }

    let mut sum = 0u32;
    for &b in &out[..pkt_len] {
        sum = sum.wrapping_add(b as u32);
    }
    out[3] = 0u8.wrapping_sub((sum & 0xff) as u8);

    Ok(pkt_len)
}

/// Packs an HDMI 2.1 Dolby Vision VSEM Data Set (`ds_payload`) into 31-byte EMP packets.
pub fn vsem_pack(ds_payload: &[u8], emp_out: &mut [u8]) -> Result<usize, Error> {
    let ds_len = ds_payload.len();
    if ds_len < 6 || ds_len > 3900 {
        return Err(Error::InvalidArgs);
    }

    let total_ds = ds_len + 4;
    let crc = crc32_mpeg2(&ds_payload[6..], 0);

    let mut num_pkts = 1usize;
    if total_ds > 21 {
        num_pkts += (total_ds - 21 + 27) / 28;
    }
    if num_pkts > 255 || num_pkts * 31 > emp_out.len() {
        return Err(Error::Overflow);
    }

    let mut full_ds = [0u8; 4096];
    full_ds[..ds_len].copy_from_slice(ds_payload);
    full_ds[ds_len..ds_len + 4].copy_from_slice(&crc.to_be_bytes());

    let mut ds_off = 0usize;
    for p in 0..num_pkts {
        let pkt = &mut emp_out[p * 31..(p + 1) * 31];
        for b in pkt.iter_mut() {
            *b = 0;
        }
        pkt[0] = 0x7f;
        pkt[1] = (if p == 0 { 0x80 } else { 0x00 }) | (if p + 1 == num_pkts { 0x40 } else { 0x00 });
        pkt[2] = p as u8;

        if p == 0 {
            pkt[3] = 0x84; // New=1, VFR=1
            pkt[4] = 0x00;
            pkt[5] = 0x00;
            pkt[6] = 0x00;
            pkt[7] = 0x00;
            pkt[8] = ((total_ds >> 8) & 0xff) as u8;
            pkt[9] = (total_ds & 0xff) as u8;

            let chunk = total_ds.min(21);
            pkt[10..10 + chunk].copy_from_slice(&full_ds[..chunk]);
            ds_off = chunk;
        } else {
            let rem = total_ds - ds_off;
            let chunk = rem.min(28);
            pkt[3..3 + chunk].copy_from_slice(&full_ds[ds_off..ds_off + chunk]);
            ds_off += chunk;
        }
    }

    Ok(num_pkts * 31)
}

/// Unpacks 31-byte HDMI 2.1 Dolby Vision VSEM EMP packets and verifies CRC-32.
pub fn vsem_unpack(emp_in: &[u8], ds_out: &mut [u8]) -> Result<usize, Error> {
    if emp_in.len() < 31 {
        return Err(Error::InvalidArgs);
    }
    if (emp_in[1] & 0x80) == 0 {
        return Err(Error::Framing);
    }

    let total_ds = (((emp_in[8] as u16) << 8) | (emp_in[9] as u16)) as usize;
    if total_ds < 10 || total_ds > 4040 {
        return Err(Error::OutOfRange);
    }
    let payload_len = total_ds - 4;
    if payload_len > ds_out.len() {
        return Err(Error::Overflow);
    }

    let mut full_ds = [0u8; 4096];
    let mut copied = total_ds.min(21);
    full_ds[..copied].copy_from_slice(&emp_in[10..10 + copied]);

    let mut found_last = (emp_in[1] & 0x40) != 0;
    let mut pkt_idx = 1usize;

    while !found_last && copied < total_ds {
        let next_end = (pkt_idx + 1) * 31;
        if next_end > emp_in.len() {
            return Err(Error::Truncated);
        }
        let pkt = &emp_in[pkt_idx * 31..next_end];
        found_last = (pkt[1] & 0x40) != 0;
        let rem = total_ds - copied;
        let chunk = rem.min(28);
        full_ds[copied..copied + chunk].copy_from_slice(&pkt[3..3 + chunk]);
        copied += chunk;
        pkt_idx += 1;
    }

    if !found_last || copied < total_ds {
        return Err(Error::Truncated);
    }

    if crc32_mpeg2(&full_ds[6..total_ds], 0) != 0 {
        return Err(Error::BadCrc);
    }

    ds_out[..payload_len].copy_from_slice(&full_ds[..payload_len]);
    Ok(payload_len)
}
