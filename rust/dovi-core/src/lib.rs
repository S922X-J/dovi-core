// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room `#![no_std]` Dolby Vision core engine.
//!
//! Zero external dependencies and zero heap allocation (`no_std`, no `alloc`),
//! designed to run identically in userspace or kernel-space (`rust/kernel`) and
//! verified bit-for-bit against the clean-room C11 reference library.

#![cfg_attr(not(any(test, feature = "std")), no_std)]

pub mod bitstream;
pub mod crc32;
pub mod ctrl;
pub mod rpu;
pub mod tm_lut;
pub mod vsvdb;

#[cfg(feature = "c-ffi")]
pub mod ffi;

/// Error codes matching `enum dovi_rpu_status` in `include/dovi_rpu.h`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    InvalidArgs,
    Framing,
    Truncated,
    OutOfRange,
    BadCrc,
    NoPrevRpu,
    Overflow,
}

impl Error {
    pub const fn to_errno(self) -> i32 {
        match self {
            Self::InvalidArgs => -1,
            Self::Framing => -2,
            Self::Truncated => -3,
            Self::OutOfRange => -4,
            Self::BadCrc => -5,
            Self::NoPrevRpu => -6,
            Self::Overflow => -7,
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::bitstream::{strip_emulation, BitReader};
    use crate::crc32::crc32_mpeg2;
    use crate::ctrl::{
        build_hdr10_infoframe, build_output_dm, compute_vpp_gbr_post_matrix, pack_composer_regs,
        pack_md_core3, rpu_to_comp_cfg, synthesize_composer, synthesize_core3,
        synthesize_core3_tv_led_bypass, synthesize_dm_reg1, synthesize_dm_reg2, ComposerRegIpcore,
        Core3OpMode, Hdr10InfoFrame, MdRegIpcore3, RpuExtConfigFixptMain, SignalFormat,
        CORE3_DIAG_LLDV_RGB444, CORE3_DIAG_LLDV_YUV422, CORE3_DIAG_NONE,
    };
    use crate::rpu::{
        dm_to_bytes, parse_rpu, DmData, DmExtBlock, ParseOptions, RpuParsed, RpuParser,
        MAX_EXT_BLOCKS,
    };
    use crate::tm_lut::{
        extract_trim_params, fill_g2l_lut, fill_identity_lut, fill_tm_lut_ext, l_to_pq12,
        pq12_to_l, DmLut, G2lMode, TrimParams,
    };
    use crate::vsvdb::{build_vsif, parse_vsvdb, vsem_pack, vsem_unpack, VsifParam};
    use crate::Error;

    // Live LG OLED VSVDB captured from EDID (`eb0146d000480a7e86607694`)
    const LG_OLED_VSVDB: [u8; 12] = [
        0xeb, 0x01, 0x46, 0xd0, 0x00, 0x48, 0x0a, 0x7e, 0x86, 0x60, 0x76, 0x94,
    ];

    // Real Profile 7 FEL 140-byte RPU vector (with HEVC Annex-B 00 00 00 01 7c 01 19 prefix)
    fn sample_p7_fel_rpu() -> Option<std::vec::Vec<u8>> {
        let rel = "artifacts/dovi-ko-reverse-eng-fmw/oracle/derivatives/resume-20261014/first-candidate.bin";
        let repo_root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let direct = repo_root.join(rel);
        if let Ok(bytes) = std::fs::read(&direct) {
            return Some(bytes);
        }
        // Resolve main repository root when running inside a git worktree.
        if let Ok(git_file) = std::fs::read_to_string(repo_root.join(".git")) {
            if let Some(gitdir) = git_file.trim().strip_prefix("gitdir:") {
                let gitdir_path = std::path::Path::new(gitdir.trim());
                if let Some(main_root) = gitdir_path
                    .parent()
                    .and_then(|p| p.parent())
                    .and_then(|p| p.parent())
                {
                    if let Ok(bytes) = std::fs::read(main_root.join(rel)) {
                        return Some(bytes);
                    }
                }
            }
        }
        None
    }

    #[test]
    fn crc32_mpeg2_known_vector() {
        assert_eq!(crc32_mpeg2(b"123456789", 0), 0x0376_e6e7);
        assert_eq!(crc32_mpeg2(&[], 0), 0xffff_ffff);
    }

    #[test]
    fn emulation_prevention_strip() {
        let src = [0x00, 0x00, 0x03, 0x00, 0x00, 0x03, 0x01, 0xaa];
        let mut dst = [0u8; 8];
        let n = strip_emulation(&src, &mut dst).unwrap();
        assert_eq!(&dst[..n], &[0x00, 0x00, 0x00, 0x00, 0x01, 0xaa]);

        let mut tiny = [0u8; 2];
        assert_eq!(strip_emulation(&src, &mut tiny), Err(Error::Overflow));
    }

    #[test]
    fn bitstream_exp_golomb_and_bounds() {
        // ue: 1 -> 0, 010 -> 1, 011 -> 2, 00100 -> 3 => 0b1_010_011_0 0100_0000 = 0xa6, 0x40
        let data = [0xa6u8, 0x40];
        let mut bs = BitReader::new(&data, 16);
        assert_eq!(bs.read_ue(), Ok(0));
        assert_eq!(bs.read_ue(), Ok(1));
        assert_eq!(bs.read_ue(), Ok(2));
        assert_eq!(bs.read_ue(), Ok(3));
        assert_eq!(bs.read_u(32), Err(Error::Truncated));

        // 32 leading zeros must fail cleanly, never shift-overflow
        let zeros = [0u8; 8];
        let mut zbs = BitReader::new(&zeros, 64);
        assert_eq!(zbs.read_ue(), Err(Error::Truncated));
    }

    #[test]
    fn parse_real_profile7_fel_and_negative_cases() {
        let Some(raw) = sample_p7_fel_rpu() else {
            return;
        };
        let mut parser = RpuParser::new();
        let rpu = parser.parse(&raw, ParseOptions::STRICT).unwrap();

        assert!(rpu.crc32_valid);
        assert!(rpu.has_mapping);
        assert!(rpu.has_dm);
        assert_eq!(rpu.header.rpu_type, 2);
        assert_eq!(rpu.header.vdr_rpu_profile, 1); // Profile 7 encodes vdr_rpu_profile=1 + disable_residual_flag=false
        assert!(!rpu.header.disable_residual_flag);
        assert!(!rpu.mel_detected);
        assert_eq!(rpu.dm.signal_eotf, 65535);
        assert_eq!(rpu.dm.signal_bit_depth, 12);
        assert_eq!(rpu.dm.source_min_pq, 0);
        assert_eq!(rpu.dm.source_max_pq, 4095);
        assert_eq!(rpu.dm.source_diagonal, 42);
        assert_eq!(rpu.dm.num_ext_blocks, 0);

        let mut dm_bytes = [0u8; 512];
        let dm_len = dm_to_bytes(&rpu.dm, &mut dm_bytes).unwrap();
        assert_eq!(dm_len, 71);
        assert_eq!(dm_bytes[0], 0x00);
        assert_eq!(dm_bytes[1], 0x01);
        assert_eq!(dm_bytes[70], 0x00);

        // Corrupt 1 payload byte -> strict CRC rejects with BadCrc
        let mut bad = raw.clone();
        bad[12] ^= 0x01;
        assert_eq!(parse_rpu(&bad, ParseOptions::STRICT), Err(Error::BadCrc));

        // Truncate at every prefix length -> must return Err, never panic
        for cut in 0..raw.len() {
            let res = parse_rpu(&raw[..cut], ParseOptions::STRICT);
            assert!(res.is_err(), "truncated length {cut} unexpectedly succeeded");
        }
    }

    #[test]
    fn vsvdb_lg_oled_and_vsif_checksum() {
        let v = parse_vsvdb(&LG_OLED_VSVDB).unwrap();
        assert!(v.valid);
        assert_eq!(v.version, 2);
        assert_eq!(v.length, 12);
        assert!(v.std_mode);
        assert!(v.low_latency);
        assert_eq!(v.v2_interface, 2); // Std + LL (no 444)
        assert_eq!(v.supports_10b_12b_444, 0);

        // TV-LED: src_dm_version=0, backlight_ctrl_md_present=0 -> PB4=0x02, PB5=0x00, PB6=0x00
        let param_tv = VsifParam {
            dolby_vision_signal: 1,
            lowlatency: 0,
            backlight_ctrl_md_present: 0,
            eff_tmax_pq: 0x0bd6, // must be masked to 0 when backlight_ctrl_md_present==0
            src_dm_version: 0,
            ..VsifParam::default()
        };
        let mut pkt = [0u8; 32];
        let n = build_vsif(Some(&v), &param_tv, &mut pkt).unwrap();
        assert_eq!(n, 31);
        assert_eq!(pkt[7], 0x02);
        assert_eq!(pkt[8], 0x00);
        assert_eq!(pkt[9], 0x00);
        let sum: u8 = pkt[..n].iter().fold(0u8, |acc, &b| acc.wrapping_add(b));
        assert_eq!(sum, 0, "InfoFrame checksum must sum to 0 mod 256");

        // LLDV with backlight_ctrl_md_present=0 -> PB4=0x03, PB5=0x00, PB6=0x00
        let param_ll = VsifParam {
            dolby_vision_signal: 1,
            lowlatency: 1,
            backlight_ctrl_md_present: 0,
            eff_tmax_pq: 0x0bd6,
            src_dm_version: 0,
            ..VsifParam::default()
        };
        let n = build_vsif(Some(&v), &param_ll, &mut pkt).unwrap();
        assert_eq!(n, 31);
        assert_eq!(pkt[7], 0x03);
        assert_eq!(pkt[8], 0x00);
        assert_eq!(pkt[9], 0x00);
        assert_eq!(pkt[..n].iter().fold(0u8, |a, &b| a.wrapping_add(b)), 0);

        // backlight_ctrl_md_present=1 -> PB5=0x8b, PB6=0xd6
        let param_bl = VsifParam {
            dolby_vision_signal: 1,
            lowlatency: 1,
            backlight_ctrl_md_present: 1,
            eff_tmax_pq: 0x0bd6,
            src_dm_version: 0,
            ..VsifParam::default()
        };
        let n = build_vsif(Some(&v), &param_bl, &mut pkt).unwrap();
        assert_eq!(n, 31);
        assert_eq!(pkt[7], 0x03);
        assert_eq!(pkt[8], 0x8b);
        assert_eq!(pkt[9], 0xd6);
        assert_eq!(pkt[..n].iter().fold(0u8, |a, &b| a.wrapping_add(b)), 0);
    }

    #[test]
    fn vsem_pack_unpack_roundtrip_and_crc_check() {
        let mut ds = [0u8; 96];
        for (i, b) in ds.iter_mut().enumerate() {
            *b = (i as u8).wrapping_mul(17).wrapping_add(3);
        }
        let mut emp = [0u8; 256];
        let emp_len = vsem_pack(&ds, &mut emp).unwrap();
        assert_eq!(emp_len % 31, 0);

        let mut unpacked = [0u8; 128];
        let ulen = vsem_unpack(&emp[..emp_len], &mut unpacked).unwrap();
        assert_eq!(ulen, ds.len());
        assert_eq!(&unpacked[..ulen], &ds[..]);

        // Corrupt a payload byte in continuation packet -> BadCrc
        emp[40] ^= 0x80;
        assert_eq!(vsem_unpack(&emp[..emp_len], &mut unpacked), Err(Error::BadCrc));
    }

    #[test]
    fn st2084_and_tm_lut_monotonicity() {
        assert_eq!(pq12_to_l(0), 0);
        assert_eq!(pq12_to_l(20), 0x0000_00a7); // Golden LG OLED LLDV t_min_pq=20
        assert_eq!(pq12_to_l(3030), 0x0dfc_4017); // Golden LG OLED LLDV t_max_pq=3030
        assert_eq!(pq12_to_l(4095), 2_621_440_000);
        assert_eq!(l_to_pq12(0), 0);
        assert_eq!(l_to_pq12(2_621_440_000), 4095);

        let mut prev = 0u32;
        for pq in 0..=4095u16 {
            let l = pq12_to_l(pq);
            assert!(l >= prev);
            prev = l;
            let rt = l_to_pq12(l);
            assert!(rt.abs_diff(pq) <= 1, "pq={pq} -> l={l} -> rt={rt}");
        }

        let mut lut = DmLut::default();
        fill_identity_lut(&mut lut);
        assert_eq!(lut.tm_lut_i[0], 0x0004_0000); // e0=0, e1=8 -> 8<<15
        assert_eq!(lut.tm_lut_i[255], 0x07fc_0ff0); // e0=4080, e1=4088 (Golden tv-led-dv-dump)
        assert_eq!(lut.tm_lut_s[0], 0x0800_1000);

        let trim = TrimParams {
            src_min_pq: 62,
            src_max_pq: 3696,
            src_avg_pq: 2048,
            trim_slope: 2200,
            trim_offset: 2100,
            trim_power: 1900,
            trim_chroma_wt: 2048,
            trim_sat_gain: 2250,
            has_trim: true,
        };
        fill_tm_lut_ext(&trim, 20, 3079, &mut lut);
        let first = (lut.tm_lut_i[0] & 0x7fff) as u16;
        let last = ((lut.tm_lut_i[255] >> 15) & 0x7fff) as u16;
        assert!(first >= 20 && last <= 3079 && last >= first);

        let mut g2l = [0u32; 256];
        fill_g2l_lut(G2lMode::SdrBt1886, &mut g2l);
        assert_eq!(g2l[0], 1311);
        assert_eq!(g2l[255], 26_214_400);

        // Smoke test extract_trim_params on real RPU if retained vector is present
        if let Some(raw) = sample_p7_fel_rpu() {
            let rpu = parse_rpu(&raw, ParseOptions::STRICT).unwrap();
            let extracted = extract_trim_params(Some(&rpu.dm), 3079);
            assert!(extracted.src_max_pq >= extracted.src_min_pq);
        }
    }

    #[test]
    fn core3_dm_reg3_all_modes_and_vpp_matrix() {
        // 1. TV-LED mode 5 (v2.6 standard ICtCp_DM -> IPT OMap, CoreELEC Golden verified)
        let tv5 = synthesize_core3(SignalFormat::Dovi, false, false, None);
        assert_eq!(tv5.core3_op_mode, Core3OpMode::YccTunnelRgb8 as i32);
        assert_eq!(tv5.core3_diag_ctrl, CORE3_DIAG_NONE);
        assert!(!tv5.core3_bypass_omap);
        assert!(!tv5.dovi_ll_enable);
        assert_eq!(tv5.dm_reg3.d2c_coeff1, 0x011a_4000);
        assert_eq!(tv5.dm_reg3.d2c_coeff2, 0x4000_071b);
        assert_eq!(tv5.dm_reg3.d2c_coeff3, 0xf8e5_fee6);
        assert_eq!(tv5.dm_reg3.d2c_coeff4, 0x47af_4000);
        assert_eq!(tv5.dm_reg3.d2c_coeff5, 0x000e_eb7b);
        assert_eq!(tv5.dm_reg3.b2a_coeff1, 0xfe8b_42e8);
        assert_eq!(tv5.dm_reg3.b2a_coeff2, 0xfe8b_fe8b);
        assert_eq!(tv5.dm_reg3.b2a_coeff3, 0xfe8b_42e9);
        assert_eq!(tv5.dm_reg3.b2a_coeff4, 0xfe8b_fe8b);
        assert_eq!(tv5.dm_reg3.b2a_coeff5, 0x000e_42e9);
        assert_eq!(tv5.dm_reg3.eotf_param1, 0);
        assert_eq!(tv5.dm_reg3.eotf_param2, 0x9c40_0000);
        assert_eq!(tv5.dm_reg3.ipt_scale, 0x0000_0fff);
        assert_eq!(tv5.dm_reg3.ipt_off1, 0x0000_0000);
        assert_eq!(tv5.dm_reg3.ipt_off2, 0x0000_0800);
        assert_eq!(tv5.dm_reg3.ipt_off3, 0x0000_0800);
        assert_eq!(tv5.dm_reg3.output_range1, 0x0000_fff0);
        assert_eq!(tv5.dm_reg3.output_range2, 0x0000_0000);
        assert_eq!(tv5.dm_reg3.rgb2yuv_coeff_reg1, 0x0666_0666);
        assert_eq!(tv5.dm_reg3.rgb2yuv_coeff_reg2, 0x4748_0333);
        assert_eq!(tv5.dm_reg3.rgb2yuv_coeff_reg3, 0x0656_b262);
        assert_eq!(tv5.dm_reg3.rgb2yuv_coeff_reg4, 0x05b7_0ce4);
        assert_eq!(tv5.dm_reg3.rgb2yuv_coeff_reg5, 0x000c_ed65);
        assert_eq!(tv5.dm_reg3.rgb2yuv_off0, 0x0000_0000);
        assert_eq!(tv5.dm_reg3.rgb2yuv_off1, 0x0000_0800);
        assert_eq!(tv5.dm_reg3.rgb2yuv_off2, 0x0000_0800);

        // 2. TV-LED mode 1 (legacy OMap bypass)
        let tv1 = synthesize_core3_tv_led_bypass();
        assert_eq!(tv1.core3_op_mode, Core3OpMode::IptTunnelRgb8 as i32);
        assert!(tv1.core3_bypass_omap);
        assert_eq!(tv1.core3_diag_ctrl, CORE3_DIAG_NONE);
        assert_eq!(tv1.dm_reg3.ipt_scale, 0x0000_0fff);
        assert_eq!(tv1.dm_reg3.output_range1, 0);
        assert_eq!(tv1.dm_reg3.rgb2yuv_coeff_reg1, 0);

        // 3. LLDV YUV422 (mode=2, DIAG_CTRL=0x20, fallback !vsvdb) + exact VPP GBR->YUV post-matrix
        let ll_yuv = synthesize_core3(SignalFormat::DoviLl, true, false, None);
        assert_eq!(ll_yuv.core3_op_mode, Core3OpMode::Hdr10Rgb10 as i32);
        assert_eq!(ll_yuv.core3_diag_ctrl, CORE3_DIAG_LLDV_YUV422);
        assert!(ll_yuv.dovi_ll_enable);
        assert_eq!(ll_yuv.dm_reg3.eotf_param1, 0);
        assert_eq!(ll_yuv.dm_reg3.eotf_param2, 0x0fa0_0000);
        assert_eq!(ll_yuv.dm_reg3.ipt_scale, 0x0000_0db0);
        assert_eq!(ll_yuv.dm_reg3.ipt_off1, 0x0000_0100);
        assert_eq!(ll_yuv.dm_reg3.output_range1, 0x0001_0000);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_coeff_reg1, 0x4a41_1cc5);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_coeff_reg2, 0xf05b_067e);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_coeff_reg3, 0x3803_d7a0);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_coeff_reg4, 0xcc7d_3803);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_coeff_reg5, 0x000f_fb7e);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_off0, 0x0000_0100);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_off1, 0x0000_0800);
        assert_eq!(ll_yuv.dm_reg3.rgb2yuv_off2, 0x0000_0800);

        let vpp = compute_vpp_gbr_post_matrix(&ll_yuv.dm_reg3);
        assert_eq!(vpp.coef00_01, 0x0948_00d0);
        assert_eq!(vpp.coef02_10, 0x0398_1af4);
        assert_eq!(vpp.coef11_12, 0x0700_1e0c);
        assert_eq!(vpp.coef20_21, 0x1990_1f70);
        assert_eq!(vpp.coef22, 0x0000_0700);
        assert_eq!(vpp.offset0_1, 0x0fd8_0000);
        assert_eq!(vpp.offset2, 0);
        assert_eq!(vpp.clip_bits, 0x0000_0040);

        // 3b. LLDV YUV422 with live LG OLED VSVDB (CoreELEC Golden lldv-yuv422.json)
        let lg_vsvdb = parse_vsvdb(&LG_OLED_VSVDB).unwrap();
        let ll_lg = synthesize_core3(SignalFormat::DoviLl, true, false, Some(&lg_vsvdb));
        assert_eq!(ll_lg.dm_reg3.eotf_param1, 0x0000_00a7);
        assert_eq!(ll_lg.dm_reg3.eotf_param2, 0x0dfc_4017);
        assert_eq!(ll_lg.dm_reg3.b2a_coeff1, 0xc1e5_4ced);
        assert_eq!(ll_lg.dm_reg3.b2a_coeff2, 0xef35_012d);
        assert_eq!(ll_lg.dm_reg3.b2a_coeff3, 0xfd03_23c6);
        assert_eq!(ll_lg.dm_reg3.b2a_coeff4, 0xfd6d_0016);
        assert_eq!(ll_lg.dm_reg3.b2a_coeff5, 0x000c_127d);
        assert_eq!(ll_lg.dm_reg3.rgb2yuv_coeff_reg1, 0x4a41_1cc5);

        // 4. LLDV RGB444 (mode=2, DIAG_CTRL=0x03, Q0 identity rgb2yuv)
        let ll_rgb = synthesize_core3(SignalFormat::Dovi, true, true, None);
        assert_eq!(ll_rgb.core3_op_mode, Core3OpMode::Hdr10Rgb10 as i32);
        assert_eq!(ll_rgb.core3_diag_ctrl, CORE3_DIAG_LLDV_RGB444);
        assert!(ll_rgb.dovi_ll_enable);
        assert_eq!(ll_rgb.dm_reg3.ipt_scale, 0x0000_0fff);
        assert_eq!(ll_rgb.dm_reg3.ipt_off1, 0x0000_0000);
        assert_eq!(ll_rgb.dm_reg3.output_range1, 0x0001_0000);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_coeff_reg1, 0x0000_0001);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_coeff_reg2, 0x0000_0000);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_coeff_reg3, 0x0000_0001);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_coeff_reg4, 0x0000_0000);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_coeff_reg5, 0x0000_0001);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_off0, 0);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_off1, 0);
        assert_eq!(ll_rgb.dm_reg3.rgb2yuv_off2, 0);

        // 5. HDR10 (mode=2, DIAG_CTRL=0, same dm_reg3 as fallback LLDV YUV422)
        let hdr10 = synthesize_core3(SignalFormat::Hdr10, false, false, None);
        assert_eq!(hdr10.core3_op_mode, Core3OpMode::Hdr10Rgb10 as i32);
        assert_eq!(hdr10.core3_diag_ctrl, CORE3_DIAG_NONE);
        assert_eq!(hdr10.dm_reg3, ll_yuv.dm_reg3);

        // 6. SDR8 (mode=4) & SDR10 (mode=3)
        let sdr8 = synthesize_core3(SignalFormat::Sdr, false, false, None);
        let sdr10 = synthesize_core3(SignalFormat::Sdr10, false, false, None);
        assert_eq!(sdr8.core3_op_mode, Core3OpMode::SdrRgb8 as i32);
        assert_eq!(sdr10.core3_op_mode, Core3OpMode::SdrRgb10 as i32);
        assert_eq!(sdr8.dm_reg3, sdr10.dm_reg3);
        assert_eq!(sdr8.dm_reg3.eotf_param1, 0x0000_999a);
        assert_eq!(sdr8.dm_reg3.eotf_param2, 0x0190_0000);
        assert_eq!(sdr8.dm_reg3.rgb2yuv_coeff_reg1, 0x4e53_1749);
        assert_eq!(sdr8.dm_reg3.rgb2yuv_coeff_reg2, 0xf328_07e7);
        assert_eq!(sdr8.dm_reg3.rgb2yuv_coeff_reg3, 0x3803_d4d2);
        assert_eq!(sdr8.dm_reg3.rgb2yuv_coeff_reg4, 0xcd1e_3803);
        assert_eq!(sdr8.dm_reg3.rgb2yuv_coeff_reg5, 0x000f_fadc);

        // 7. Golden Core 1A (DM_REG1_00..03 & 14..23) & Core 2A SDR OSD (DM_REG2_12..21)
        // Real studio P7/P8.1 RPU: signal_full_range_flag=1 (FULL s_range) + off_y!=0 (SMPTE CVM norm)
        let mut ycc_studio_dm = DmData {
            ycc_to_rgb_coef: [9574, 0, 13802, 9574, -1540, -5348, 9574, 17610, 0],
            ycc_to_rgb_offset: [16_777_216, 134_217_728, 134_217_728],
            rgb_to_lms_coef: [7222, 8771, 390, 2654, 12430, 1300, 0, 422, 15962],
            signal_bit_depth: 12,
            signal_color_space: 0, // YCbCr
            signal_full_range_flag: 1, // FULL s_range
            ..DmData::default()
        };
        let dm1 = synthesize_dm_reg1(Some(&ycc_studio_dm), SignalFormat::Dovi);
        assert_eq!(dm1.s_range, 0x0000_0fff);
        assert_eq!(dm1.s_range_inverse, 0x0001_0010);
        assert_eq!(dm1.frame_fmt1, 0x0012_b404); // SMPTE CVM norm (off_y != 0)
        assert_eq!(dm1.frame_fmt2, 0x0800_0100);
        assert_eq!(dm1.a2b_coeff1, 0x430f_34bd); // Golden BT.2020 * CT(0.04) Q15
        assert_eq!(dm1.a2b_coeff2, 0x1555_0833);
        assert_eq!(dm1.a2b_coeff3, 0x0e74_5c36);
        assert_eq!(dm1.a2b_coeff4, 0x09a9_0316);
        assert_eq!(dm1.a2b_coeff5, 0x000f_7341);
        assert_eq!(dm1.c2d_coeff1, 0x0800_0800); // Golden ICtCp_DM Q12
        assert_eq!(dm1.c2d_coeff2, 0x0ce9_0000);
        assert_eq!(dm1.c2d_coeff3, 0x0dad_e56a);
        assert_eq!(dm1.c2d_coeff4, 0xbc12_460d);
        assert_eq!(dm1.c2d_coeff5, 0x000c_fde1);

        // Profile 5 IPT with signal_full_range_flag=0 keeps SMPTE s_range and uses CT(0.04)*inv(CT(0.02))
        ycc_studio_dm.signal_color_space = 2; // IPT
        ycc_studio_dm.signal_full_range_flag = 0; // SMPTE
        ycc_studio_dm.ycc_to_rgb_offset[0] = 0;
        let dm1_p5 = synthesize_dm_reg1(Some(&ycc_studio_dm), SignalFormat::Dovi);
        assert_eq!(dm1_p5.s_range, (256 << 16) | 3504);
        assert_eq!(dm1_p5.frame_fmt1, 0x0010_0100); // FULL CVM norm (off_y == 0)
        assert_eq!(dm1_p5.a2b_coeff1, 0x015d_3d46);
        assert_eq!(dm1_p5.c2d_coeff1, 0x0800_0800);

        let dm2 = synthesize_dm_reg2(1920, 1080);
        assert_eq!(dm2.a2b_coeff1, 0x4fc0_25db); // Golden hdr10.json Core 2A SDR BT.709 * CT(0.04) Q15
        assert_eq!(dm2.a2b_coeff2, 0x13fe_0a64);
        assert_eq!(dm2.a2b_coeff3, 0x0eeb_5d16);
        assert_eq!(dm2.a2b_coeff4, 0x140b_047e);
        assert_eq!(dm2.a2b_coeff5, 0x000f_6775);
        assert_eq!(dm2.c2d_coeff1, 0x0800_0800); // Golden ICtCp_DM Q12
        assert_eq!(dm2.c2d_coeff5, 0x000c_fde1);

        // 8. HDR10 InfoFrame always uses BT.2020 + D65 primaries (no VSVDB override)
        let mut hdr_if = Hdr10InfoFrame::default();
        build_hdr10_infoframe(None, None, &mut hdr_if);
        assert_eq!(hdr_if.type_code, 0x87);
        assert_eq!(u16::from_le_bytes([hdr_if.primaries_x_0_lsb, hdr_if.primaries_x_0_msb]), 8500);
        assert_eq!(u16::from_le_bytes([hdr_if.primaries_y_0_lsb, hdr_if.primaries_y_0_msb]), 39850);
        assert_eq!(u16::from_le_bytes([hdr_if.primaries_x_2_lsb, hdr_if.primaries_x_2_msb]), 35400);
        assert_eq!(u16::from_le_bytes([hdr_if.primaries_y_2_lsb, hdr_if.primaries_y_2_msb]), 14600);
    }

    #[test]
    fn output_dm_and_md_reg3_edge_cases() {
        // None input -> default IPT DM + leading synthesized L1 (no unsolicited L254)
        let mut out_dm = DmData::default();
        build_output_dm(None, &mut out_dm);
        assert_eq!(out_dm.signal_eotf, 0xffff);
        assert_eq!(out_dm.signal_bit_depth, 12);
        assert_eq!(out_dm.signal_color_space, 2);
        assert_eq!(out_dm.signal_chroma_format, 1); // 4:2:2 HDMI RGB8 tunnel
        assert_eq!(out_dm.signal_full_range_flag, 1);
        assert_eq!(out_dm.source_min_pq, 0);
        assert_eq!(out_dm.source_max_pq, 3079);
        assert_eq!(out_dm.source_diagonal, 42);
        assert_eq!(out_dm.num_ext_blocks, 1);
        assert_eq!(out_dm.ext_blocks[0].level, 1);
        assert_eq!(out_dm.ext_blocks[0].length, 6);
        // min=0, max=3079 (0x0c07), avg=1539 (0x0603)
        assert_eq!(&out_dm.ext_blocks[0].payload[..6], &[0x00, 0x00, 0x0c, 0x07, 0x06, 0x03]);

        let mut dm_bytes = [0u8; 509];
        let dm_len = dm_to_bytes(&out_dm, &mut dm_bytes).unwrap();
        assert_eq!(dm_len, 82); // 71 + (5+6) L1
        assert_eq!(dm_bytes[70], 1);

        let mut md = MdRegIpcore3::default();
        pack_md_core3(&dm_bytes[..dm_len], &mut md).unwrap();
        assert_eq!(md.size, 22); // 1 + ceil(81/4)
        assert_eq!(md.raw_metadata[0], ((dm_len as u32) << 8) | (dm_bytes[0] as u32));
        // Golden MD_REG3_001 (col-0 8194 = 0x2002 -> LE32 0x0302_2000) and MD_REG3_008..013 (inv CT(0.02))
        assert_eq!(md.raw_metadata[1] & 0xffff_ff00, 0x0302_2000);
        assert_eq!(md.raw_metadata[8], 0x4200_0000);
        assert_eq!(md.raw_metadata[9], 0xfea4_feb8);
        assert_eq!(md.raw_metadata[10], 0x42a4_fea4);
        assert_eq!(md.raw_metadata[11], 0xfea4_feb8);
        assert_eq!(md.raw_metadata[12], 0x42a4_fea4);
        assert_eq!(md.raw_metadata[13], 0x00ff_ffb8);
        assert_eq!(md.raw_metadata[16], 0x0001_0102); // Golden CORE3_MD_REG3_016 (IPT, 4:2:2, Full)

        // Existing L1 must not be duplicated
        let mut out_dm2 = DmData::default();
        build_output_dm(Some(&out_dm), &mut out_dm2);
        assert_eq!(out_dm2.num_ext_blocks, 1);
        assert_eq!(out_dm2.ext_blocks[0].level, 1);

        // Native CMv4.0 L254 is preserved when present in input DM
        let mut cm4_in = DmData {
            num_ext_blocks: 1,
            ..DmData::default()
        };
        cm4_in.ext_blocks[0] = DmExtBlock {
            length: 2,
            level: 254,
            payload: [0; 64],
        };
        cm4_in.ext_blocks[0].payload[0] = 0x00;
        cm4_in.ext_blocks[0].payload[1] = 0x02;
        let mut cm4_out = DmData::default();
        build_output_dm(Some(&cm4_in), &mut cm4_out);
        assert_eq!(cm4_out.num_ext_blocks, 2);
        assert_eq!(cm4_out.ext_blocks[0].level, 1);
        assert_eq!(cm4_out.ext_blocks[1].level, 254);

        // Existing L1 at index > 0 is rotated to index 0 while preserving order (no synthetic L254)
        let mut rot_in = DmData {
            num_ext_blocks: 2,
            ..DmData::default()
        };
        rot_in.ext_blocks[0] = DmExtBlock {
            length: 2,
            level: 6,
            payload: [0; 64],
        };
        rot_in.ext_blocks[1] = DmExtBlock {
            length: 6,
            level: 1,
            payload: [0; 64],
        };
        rot_in.ext_blocks[1].payload[2] = 0x0a;
        let mut rot_out = DmData::default();
        build_output_dm(Some(&rot_in), &mut rot_out);
        assert_eq!(rot_out.num_ext_blocks, 2);
        assert_eq!(rot_out.ext_blocks[0].level, 1);
        assert_eq!(rot_out.ext_blocks[0].payload[2], 0x0a);
        assert_eq!(rot_out.ext_blocks[1].level, 6);

        // Full 64-block DM without L1 or L254 must not overflow
        let mut full_dm = DmData {
            num_ext_blocks: MAX_EXT_BLOCKS as u32,
            ..DmData::default()
        };
        for i in 0..MAX_EXT_BLOCKS {
            full_dm.ext_blocks[i] = DmExtBlock {
                length: 1,
                level: 2,
                payload: [0; 64],
            };
        }
        let mut out_full = DmData::default();
        build_output_dm(Some(&full_dm), &mut out_full);
        assert_eq!(out_full.num_ext_blocks, MAX_EXT_BLOCKS as u32);
        assert_eq!(out_full.ext_blocks[0].level, 2);

        // pack_md_core3 boundary lengths: 0, 1, 509, 510
        pack_md_core3(&[], &mut md).unwrap();
        assert_eq!(md.size, 0);
        pack_md_core3(&[0xab], &mut md).unwrap();
        assert_eq!(md.size, 1);
        assert_eq!(md.raw_metadata[0], (1 << 8) | 0xab);
        let max_buf = [0x5au8; 509];
        pack_md_core3(&max_buf, &mut md).unwrap();
        assert_eq!(md.size, 128);
        let too_big = [0x5au8; 510];
        assert_eq!(pack_md_core3(&too_big, &mut md), Err(Error::Overflow));
    }

    #[test]
    fn composer_inactive_el_zeros_nlq_and_8bit_promotion() {
        // Synthetic FEL-like RPU with non-zero NLQ parameters
        let mut rpu = RpuParsed::default();
        rpu.has_mapping = true;
        rpu.header.vdr_bit_depth_minus8 = 4; // 12-bit
        rpu.header.bl_bit_depth_minus8 = 2; // 10-bit
        rpu.header.el_bit_depth_minus8 = 2; // 10-bit
        rpu.header.coefficient_log2_denom = 14;
        rpu.header.disable_residual_flag = false;
        for c in 0..3 {
            rpu.mapping.num_pivots[c] = 2;
            rpu.mapping.pred_pivot_value[c][1] = 1023;
            rpu.mapping.poly_order[c][0] = 1;
            rpu.mapping.poly_coef_int[c][0][1] = 1;
            rpu.mapping.nlq_offset[c] = 512;
            rpu.mapping.linear_deadzone_slope[c] = 8192;
            rpu.mapping.vdr_in_max[c] = 4_194_304;
            rpu.mapping.linear_deadzone_threshold[c] = 4096;
        }

        // Active EL: NLQ offsets & coeffs populated
        let mut reg_on = ComposerRegIpcore::default();
        let active = synthesize_composer(&rpu, 3840, 2160, true, &mut reg_on).unwrap();
        assert!(active);
        assert_eq!(reg_on.el_nlq_offset_y, 512);
        assert_eq!(reg_on.el_nlq_offset_u, 512);
        assert_eq!(reg_on.el_nlq_off_v, 512);
        assert_eq!(reg_on.el_coefficient_y, [8192, 4_194_304, 4096]);
        assert_eq!(reg_on.el_coefficient_u, [8192, 4_194_304, 4096]);
        assert_eq!(reg_on.el_coefficient_v, [8192, 4_194_304, 4096]);

        // Inactive EL: disable_residual_flag forced -> all NLQ offsets & coeffs zeroed
        let mut reg_off = ComposerRegIpcore::default();
        let active_off = synthesize_composer(&rpu, 3840, 2160, false, &mut reg_off).unwrap();
        assert!(!active_off);
        assert_eq!(reg_off.el_nlq_offset_y, 0);
        assert_eq!(reg_off.el_nlq_offset_u, 0);
        assert_eq!(reg_off.el_nlq_off_v, 0);
        assert_eq!(reg_off.el_coefficient_y, [0, 0, 0]);
        assert_eq!(reg_off.el_coefficient_u, [0, 0, 0]);
        assert_eq!(reg_off.el_coefficient_v, [0, 0, 0]);

        // 8->10-bit BL & EL promotion with negative slope sign-preservation
        let mut cfg8 = RpuExtConfigFixptMain::default();
        rpu.header.bl_bit_depth_minus8 = 0;
        rpu.header.el_bit_depth_minus8 = 0;
        rpu.mapping.pred_pivot_value[0][1] = 255;
        rpu.mapping.nlq_offset[0] = 128;
        rpu.mapping.linear_deadzone_slope_int[0] = -1;
        rpu.mapping.linear_deadzone_slope[0] = 0;
        rpu_to_comp_cfg(&rpu, &mut cfg8).unwrap();
        let mut reg8 = ComposerRegIpcore::default();
        pack_composer_regs(&cfg8, 1920, 1080, &mut reg8).unwrap();
        assert_eq!(reg8.bit_depth, 10 | (10 << 4) | (12 << 8));
        assert_eq!(reg8.bl_pivot[0], 0 | (1023 << 10));
        assert_eq!(reg8.el_nlq_offset_y, 512);
        // -1.0 in Q14 = -16384; arithmetic >> 2 = -4096 -> 24-bit 2's complement 0x00ff_f000
        assert_eq!(reg8.el_coefficient_y[0], 0x00ff_f000);
    }
}
