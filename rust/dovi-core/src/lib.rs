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
pub mod hdr10plus;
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
    use crate::hdr10plus::{
        compute_l1_pq12, eval_basis_fit_q16, eval_bezier_q16, fit_basis_coeffs_q16,
        fit_bezier_to_l2, hdr10plus_to_rpu, insert_emulation, pack_vsif27, parse_t35,
        parse_t35_epb, parse_vsif27, pq12_from_0001_nits, pq12_from_01_nits, sample_tone_curve_q16,
        Hdr10PlusCtx, Hdr10PlusMd, L2Trim, L2_TRIM_NEUTRAL, MAX_P81_RPU_BYTES, PQ12_1000_NITS,
        PQ12_100_NITS, T35_HEADER, VSIF27_LEN,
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

    /// Helper: builds a clean SMPTE ST 2094-40 ITU-T T.35 payload from `Hdr10PlusMd`.
    fn build_t35_vec(md: &Hdr10PlusMd, raw_target_lum: u32, extra_window: bool) -> std::vec::Vec<u8> {
        let mut bits: std::vec::Vec<u8> = std::vec::Vec::new();
        let push_u = |bits: &mut std::vec::Vec<u8>, n: u32, v: u32| {
            for i in (0..n).rev() {
                bits.push(((v >> i) & 1) as u8);
            }
        };

        let nwin = if extra_window { 2u32 } else { 1u32 };
        push_u(&mut bits, 2, nwin);
        if extra_window {
            // Window 1 geometry (ST 2094-40 Table 1): 153 bits
            for _ in 0..4 {
                push_u(&mut bits, 16, 100);
            }
            for _ in 0..2 {
                push_u(&mut bits, 16, 50);
            }
            push_u(&mut bits, 8, 0);
            for _ in 0..3 {
                push_u(&mut bits, 16, 20);
            }
            push_u(&mut bits, 1, 0);
        }
        push_u(&mut bits, 27, raw_target_lum);
        push_u(&mut bits, 1, 0); // targeted_system_display_actual_peak_luminance_flag

        for _ in 0..nwin {
            for &m in &md.maxscl_01 {
                push_u(&mut bits, 17, m);
            }
            push_u(&mut bits, 17, md.avg_maxrgb_01);
            push_u(&mut bits, 4, md.num_dist as u32);
            for i in 0..(md.num_dist as usize) {
                push_u(&mut bits, 7, md.dist_pct[i] as u32);
                push_u(&mut bits, 17, md.dist_val_01[i]);
            }
            push_u(&mut bits, 10, 25); // fraction_bright_pixels
        }

        push_u(&mut bits, 1, 0); // mastering_display_actual_peak_luminance_flag

        for _ in 0..nwin {
            push_u(&mut bits, 1, u32::from(md.tone_mapping_flag));
            if md.tone_mapping_flag {
                push_u(&mut bits, 12, md.knee_x_12 as u32);
                push_u(&mut bits, 12, md.knee_y_12 as u32);
                push_u(&mut bits, 4, md.num_anchors as u32);
                for i in 0..(md.num_anchors as usize) {
                    push_u(&mut bits, 10, md.anchors_10[i] as u32);
                }
            }
            push_u(&mut bits, 1, u32::from(md.color_sat_flag));
            if md.color_sat_flag {
                push_u(&mut bits, 6, md.color_sat_weight as u32);
            }
        }

        let mut out = std::vec::Vec::new();
        out.extend_from_slice(&T35_HEADER);
        out.push(1); // application_version = 1
        let nbytes = (bits.len() + 7) / 8;
        for byte_idx in 0..nbytes {
            let mut b = 0u8;
            for bit in 0..8 {
                let idx = byte_idx * 8 + bit;
                if idx < bits.len() && bits[idx] != 0 {
                    b |= 1u8 << (7 - bit);
                }
            }
            out.push(b);
        }
        out
    }

    fn sample_hdr10plus_4000_nit() -> Hdr10PlusMd {
        let mut m = Hdr10PlusMd::default();
        m.target_display_max_lum_0001 = 4_000_000; // 400 nits
        m.maxscl_01 = [38_000, 40_000, 32_000]; // up to 4000 nits (0.1-nit units)
        m.avg_maxrgb_01 = 2_500; // 250 nits linear avg (skewed by highlights)
        m.num_dist = 10;
        let pcts = [1u8, 5, 10, 25, 50, 75, 90, 95, 98, 99];
        // Skewed highlight scene: most pixels <= 100 nits, top 1% spikes to 4000 nits
        let vals = [1u32, 10, 30, 120, 350, 800, 2_000, 6_000, 18_000, 40_000];
        for i in 0..10 {
            m.dist_pct[i] = pcts[i];
            m.dist_val_01[i] = vals[i];
        }
        m.tone_mapping_flag = true;
        // Realistic C1-smooth 4000 -> 400 nit knee + 9 ST 2094-40 §6.2.4 relative [0..1023] anchors
        m.knee_x_12 = 2048; // ~0.50
        m.knee_y_12 = 2834; // ~0.692
        m.num_anchors = 9;
        let anchors = [230u16, 444, 617, 747, 838, 900, 942, 974, 1000];
        for i in 0..9 {
            m.anchors_10[i] = anchors[i];
        }
        m.color_sat_flag = true;
        m.color_sat_weight = 10; // 1.25x -> +256 around 2048
        m
    }

    #[test]
    fn hdr10plus_t35_and_vsif27_parsing_roundtrip() {
        let orig = sample_hdr10plus_4000_nit();

        // 1. Clean T.35 (1 cd/m^2 target display scaling: 400 -> 4_000_000 x0.0001)
        let t35_1nit = build_t35_vec(&orig, 400, false);
        let parsed = parse_t35(&t35_1nit).unwrap();
        assert_eq!(parsed, orig);

        // 2. Clean T.35 (0.0001 cd/m^2 target display scaling: 4_000_000) + 2 windows
        let t35_subnit = build_t35_vec(&orig, 4_000_000, true);
        let parsed2 = parse_t35(&t35_subnit).unwrap();
        assert_eq!(parsed2, orig);

        // 3. T.35 with H.265 0x00 0x00 0x03 EPB inserted
        let mut ebsp = [0u8; 256];
        let ebsp_len = insert_emulation(&t35_1nit, &mut ebsp).unwrap();
        let parsed_epb = parse_t35_epb(&ebsp[..ebsp_len]).unwrap();
        assert_eq!(parsed_epb, orig);

        // 4. Negative T.35 framing / truncation / out-of-range cases
        assert_eq!(parse_t35(&t35_1nit[..5]), Err(Error::InvalidArgs));
        let mut bad_hdr = t35_1nit.clone();
        bad_hdr[0] = 0x00;
        assert_eq!(parse_t35(&bad_hdr), Err(Error::Framing));
        let mut bad_ver = t35_1nit.clone();
        bad_ver[6] = 2;
        assert_eq!(parse_t35(&bad_ver), Err(Error::Framing));
        for cut in 0..20 {
            assert!(parse_t35(&t35_1nit[..cut]).is_err());
        }

        // 5. 27-byte CTA-861 HDR10+ HDMI VSIF pack -> parse round-trip
        let mut vsif = [0u8; VSIF27_LEN];
        pack_vsif27(&orig, &mut vsif);
        assert_eq!(&vsif[..3], &[0x8b, 0x84, 0x90]);
        let parsed_vsif = parse_vsif27(&vsif).unwrap();
        assert_eq!(parsed_vsif.num_dist, 9);
        assert_eq!(parsed_vsif.num_anchors, 9);
        assert!(parsed_vsif.tone_mapping_flag);
        // 32-nit quantization of 400 nits -> 13*32 = 416 nits
        assert_eq!(parsed_vsif.target_display_max_lum_0001, 4_160_000);
        // Knee & anchors survive 10-bit / 8-bit VSIF quantization within 4 LSBs
        assert!(parsed_vsif.knee_x_12.abs_diff(orig.knee_x_12) <= 4);
        assert!(parsed_vsif.knee_y_12.abs_diff(orig.knee_y_12) <= 4);
        for i in 0..9 {
            assert!(parsed_vsif.anchors_10[i].abs_diff(orig.anchors_10[i]) <= 4);
        }

        // Negative VSIF checks
        assert_eq!(parse_vsif27(&vsif[..26]), Err(Error::Truncated));
        let mut bad_oui = vsif;
        bad_oui[2] = 0x00;
        assert_eq!(parse_vsif27(&bad_oui), Err(Error::Framing));
    }

    #[test]
    fn hdr10plus_l1_quadrature_and_shot_hysteresis() {
        let mut md = sample_hdr10plus_4000_nit();
        md.has_mdcv = true;
        md.has_cll = true;
        md.min_lum_10000 = 50; // 0.005 nits -> derives source_min_pq = 62
        md.max_lum = 4000; // 4000 nits -> derives source_max_pq = 3696
        md.max_cll = 3980;
        md.max_fall = 250;

        let l1 = compute_l1_pq12(&md, 62);
        assert!(l1.max_pq.abs_diff(3696) <= 2, "max_pq={}", l1.max_pq);
        assert_eq!(l1.min_pq, 62);
        // Jensen's inequality check: PQ-domain quadrature avg_pq < PQ12(avg_maxrgb=250 nits)
        let pq_of_linear_avg = pq12_from_01_nits(md.avg_maxrgb_01);
        assert!(
            l1.avg_pq < pq_of_linear_avg,
            "expected PQ quadrature avg {} < PQ(linear avg) {}",
            l1.avg_pq,
            pq_of_linear_avg
        );
        assert!(l1.min_pq < l1.avg_pq && l1.avg_pq < l1.max_pq);

        // Dark scene floor: peak 20 nits must still floor L1 max_pq at 2081 (100 nits)
        let mut dark = Hdr10PlusMd::default();
        dark.maxscl_01 = [200, 200, 200]; // 20 nits
        dark.avg_maxrgb_01 = 50; // 5 nits
        let dark_l1 = compute_l1_pq12(&dark, 62);
        assert_eq!(dark_l1.max_pq, PQ12_100_NITS);
        assert!(dark_l1.min_pq < dark_l1.avg_pq && dark_l1.avg_pq < dark_l1.max_pq);

        // Stateful shot hysteresis + intra-shot 3/4 EMA
        let mut ctx = Hdr10PlusCtx::new();
        let mut rpu_buf = [0u8; MAX_P81_RPU_BYTES];

        // Frame 0: initial frame -> scene_refresh_flag = 1, MDCV derived PQ12
        let n0 = hdr10plus_to_rpu(Some(&mut ctx), &md, &mut rpu_buf).unwrap();
        let p0 = parse_rpu(&rpu_buf[..n0], ParseOptions::STRICT).unwrap();
        assert_eq!(p0.dm.scene_refresh_flag, 1);
        assert_eq!(p0.dm.source_min_pq, 62);
        assert!(p0.dm.source_max_pq.abs_diff(3696) <= 2);
        assert_eq!(ctx.prev_avg_pq, l1.avg_pq);

        // Frame 1: slight intra-shot jitter -> scene_refresh_flag = 0 + EMA
        let mut jitter = md;
        jitter.dist_val_01[4] = 450;
        jitter.dist_val_01[5] = 950;
        let raw_jitter = compute_l1_pq12(&jitter, 62);
        assert!(raw_jitter.avg_pq.abs_diff(l1.avg_pq) < 128);
        let n1 = hdr10plus_to_rpu(Some(&mut ctx), &jitter, &mut rpu_buf).unwrap();
        let p1 = parse_rpu(&rpu_buf[..n1], ParseOptions::STRICT).unwrap();
        assert_eq!(p1.dm.scene_refresh_flag, 0);
        assert!(ctx.prev_avg_pq >= l1.avg_pq.min(raw_jitter.avg_pq));
        assert!(ctx.prev_avg_pq <= l1.avg_pq.max(raw_jitter.avg_pq));

        // Frame 2: hard cut to dark scene -> scene_refresh_flag = 1 and immediate snap
        let n2 = hdr10plus_to_rpu(Some(&mut ctx), &dark, &mut rpu_buf).unwrap();
        let p2 = parse_rpu(&rpu_buf[..n2], ParseOptions::STRICT).unwrap();
        assert_eq!(p2.dm.scene_refresh_flag, 1);
        assert_eq!(ctx.prev_max_pq, dark_l1.max_pq);

        // Frame 3: same dark scene but Bézier anchor change -> scene_refresh_flag = 1
        let mut dark_tm = dark;
        dark_tm.tone_mapping_flag = true;
        dark_tm.knee_x_12 = 1024;
        dark_tm.knee_y_12 = 1024;
        dark_tm.num_anchors = 1;
        dark_tm.anchors_10[0] = 600;
        let n3 = hdr10plus_to_rpu(Some(&mut ctx), &dark_tm, &mut rpu_buf).unwrap();
        let p3 = parse_rpu(&rpu_buf[..n3], ParseOptions::STRICT).unwrap();
        assert_eq!(p3.dm.scene_refresh_flag, 1);
    }

    #[test]
    fn hdr10plus_bezier_de_casteljau_and_pseudoinverse_l2_accuracy() {
        // 1. Verify Q16 integer De Casteljau (ST 2094-40 §6.2.4 relative [0, 1] anchors)
        //    against exact f64 Bernstein polynomial for degrees 1..=16
        for n_anchors in [0u8, 1, 3, 6, 9, 15] {
            let mut m = Hdr10PlusMd::default();
            m.tone_mapping_flag = true;
            m.knee_x_12 = 819; // ~0.2
            m.knee_y_12 = 1024; // ~0.25
            m.num_anchors = n_anchors;
            for i in 0..(n_anchors as usize) {
                let frac = (i as f64 + 1.0) / (n_anchors as f64 + 1.0);
                // Concave monotonic roll-off curve in relative [0, 1] above KP_y
                let v = frac.powf(0.65);
                m.anchors_10[i] = (v * 1023.0).round() as u16;
            }
            let got = eval_bezier_q16(&m);

            let deg = (n_anchors as usize) + 1;
            let mut ctrl = std::vec::Vec::with_capacity(deg + 1);
            ctrl.push(0.0);
            for i in 0..(n_anchors as usize) {
                ctrl.push((m.anchors_10[i] as f64) / 1023.0);
            }
            ctrl.push(1.0);

            for j in 0..=16usize {
                let t = (j as f64) / 16.0;
                let mut b = ctrl.clone();
                for r in 1..=deg {
                    for p in 0..=(deg - r) {
                        b[p] = (1.0 - t) * b[p] + t * b[p + 1];
                    }
                }
                let expected_q16 = (b[0] * 65536.0).round() as i64;
                let diff = (got[j] as i64 - expected_q16).abs();
                assert!(
                    diff <= 4,
                    "De Casteljau mismatch deg={deg} j={j}: got={} exp={expected_q16}",
                    got[j]
                );
            }
        }

        // 1b. Verify ST 2094-40 §6.2.4 C1 linear identity: KP_x = KP_y = 0.5, N = 10,
        //     P_i = i / 10 (e.g. P_1 = 0.1 = 102) reproduces O(u) = u without dipping below KP_y
        let mut id_tm = Hdr10PlusMd::default();
        id_tm.tone_mapping_flag = true;
        id_tm.knee_x_12 = 2048;
        id_tm.knee_y_12 = 2048;
        id_tm.num_anchors = 9;
        let lin_anchors = [102u16, 205, 307, 409, 512, 614, 716, 818, 921];
        for i in 0..9 {
            id_tm.anchors_10[i] = lin_anchors[i];
        }
        let id_curve = sample_tone_curve_q16(&id_tm);
        let ky_q16 = (2048i32 << 16) / 4095;
        for k in 1..=15usize {
            let expected = (k as i32) << 12;
            assert!(
                id_curve[k - 1].abs_diff(expected) <= 32,
                "ST 2094-40 identity mismatch at k={k}: got={} exp={expected}",
                id_curve[k - 1]
            );
            if k >= 8 {
                assert!(
                    id_curve[k - 1] >= ky_q16 - 16,
                    "curve dipped below KP_y above knee at k={k}: got={} ky={ky_q16}",
                    id_curve[k - 1]
                );
            }
        }

        // 1c. Verify 0-anchor 2-segment piecewise linear knee (deg=1) fits non-neutral trims
        let mut knee_only = Hdr10PlusMd::default();
        knee_only.tone_mapping_flag = true;
        knee_only.knee_x_12 = 1638; // 0.40
        knee_only.knee_y_12 = 2457; // 0.60 (lifted midtones)
        knee_only.num_anchors = 0;
        let l2_knee = fit_bezier_to_l2(&knee_only, 2667);
        assert_ne!(l2_knee.trim_power, L2_TRIM_NEUTRAL);

        // 2. Verify exact 3x15 pseudoinverse recovery on arbitrary basis combinations
        for &(c0, c1, c2) in &[
            (0i32, 0i32, 0i32),
            (2048, -4096, 6144),
            (-3200, 5120, -4800),
            (1234, 2345, -3456),
        ] {
            let dy = eval_basis_fit_q16(c0, c1, c2);
            let (g0, g1, g2) = fit_basis_coeffs_q16(&dy);
            assert!((g0 - c0).abs() <= 2, "c0={c0} g0={g0}");
            assert!((g1 - c1).abs() <= 2, "c1={c1} g1={g1}");
            assert!((g2 - c2).abs() <= 4, "c2={c2} g2={g2}");
        }

        // 3. Verify L2 fit properties & neutral fallback when tone_mapping_flag = false
        let md = sample_hdr10plus_4000_nit();
        let t_disp_pq = pq12_from_0001_nits(md.target_display_max_lum_0001);
        let l2_disp = fit_bezier_to_l2(&md, t_disp_pq);
        assert_eq!(l2_disp.target_max_pq, t_disp_pq);
        assert_eq!(l2_disp.trim_chroma_weight, L2_TRIM_NEUTRAL);
        assert_eq!(l2_disp.ms_weight, L2_TRIM_NEUTRAL);
        assert_eq!(l2_disp.trim_saturation_gain, 2304); // color_sat_weight=10 -> +256

        let mut no_tm = md;
        no_tm.tone_mapping_flag = false;
        no_tm.color_sat_flag = false;
        assert_eq!(fit_bezier_to_l2(&no_tm, t_disp_pq), L2Trim::neutral(t_disp_pq));
    }

    #[test]
    fn hdr10plus_p81_rpu_pack_epb_and_roundtrip_parse() {
        let mut md = sample_hdr10plus_4000_nit();
        md.has_mdcv = true;
        md.has_cll = true;
        md.source_min_pq = 62;
        md.source_max_pq = 3696;
        md.max_lum = 4000;
        md.min_lum_10000 = 50;
        md.max_cll = 3980;
        md.max_fall = 250;

        let t35 = build_t35_vec(&md, 400, false);
        let mut parsed_md = parse_t35(&t35).unwrap();
        parsed_md.has_mdcv = true;
        parsed_md.has_cll = true;
        parsed_md.source_min_pq = 62;
        parsed_md.source_max_pq = 3696;
        parsed_md.max_lum = 4000;
        parsed_md.min_lum_10000 = 50;
        parsed_md.max_cll = 3980;
        parsed_md.max_fall = 250;

        let mut ctx = Hdr10PlusCtx::new();
        let mut rpu_bytes = [0u8; MAX_P81_RPU_BYTES];
        let rpu_len = hdr10plus_to_rpu(Some(&mut ctx), &parsed_md, &mut rpu_bytes).unwrap();
        let raw = &rpu_bytes[..rpu_len];

        // Framing: starts with 0x19, ends with 0x80, zero unescaped 00 00 {00..02} after 0x19
        assert_eq!(raw[0], 0x19);
        assert_eq!(raw[raw.len() - 1], 0x80);
        for w in raw[1..].windows(3) {
            assert!(
                !(w[0] == 0x00 && w[1] == 0x00 && w[2] <= 0x02),
                "unescaped Annex-B start code sequence found in packed RPU: {w:02x?}"
            );
        }

        // Round-trip through dovi-core's strict RPU parser (CRC-32 verified!)
        let parsed = parse_rpu(raw, ParseOptions::STRICT).unwrap();
        assert!(parsed.crc32_valid);
        assert!(parsed.has_mapping);
        assert!(parsed.has_dm);
        assert_eq!(parsed.header.rpu_type, 2);
        assert_eq!(parsed.header.rpu_format, 18);
        assert_eq!(parsed.header.vdr_rpu_profile, 1);
        assert_eq!(parsed.header.coefficient_log2_denom, 13);
        assert_eq!(parsed.header.bl_bit_depth_minus8, 2);
        assert_eq!(parsed.header.vdr_bit_depth_minus8, 4);
        assert!(parsed.header.disable_residual_flag);
        assert_eq!(parsed.dm.scene_refresh_flag, 1);
        assert_eq!(parsed.dm.signal_eotf, 0xffff);
        assert_eq!(parsed.dm.signal_bit_depth, 12);
        assert_eq!(parsed.dm.source_min_pq, 62);
        assert_eq!(parsed.dm.source_max_pq, 3696);
        assert_eq!(parsed.dm.source_diagonal, 42);

        // CMv2.9 extension blocks: L1 + 2x L2 + L6 = 4 blocks, NO unsolicited L254!
        assert_eq!(parsed.dm.num_ext_blocks, 4);
        assert_eq!(parsed.dm.ext_blocks[0].level, 1);
        assert_eq!(parsed.dm.ext_blocks[1].level, 2);
        assert_eq!(parsed.dm.ext_blocks[2].level, 2);
        assert_eq!(parsed.dm.ext_blocks[3].level, 6);
        for i in 0..(parsed.dm.num_ext_blocks as usize) {
            assert_ne!(parsed.dm.ext_blocks[i].level, 254, "must not synthesize L254");
        }

        // Verify parsed L1 & L6 values
        let l1_p = &parsed.dm.ext_blocks[0].payload;
        assert_eq!(u16::from_be_bytes([l1_p[0], l1_p[1]]), ctx.prev_min_pq);
        assert_eq!(u16::from_be_bytes([l1_p[2], l1_p[3]]), ctx.prev_max_pq);
        assert_eq!(u16::from_be_bytes([l1_p[4], l1_p[5]]), ctx.prev_avg_pq);

        let l6_p = &parsed.dm.ext_blocks[3].payload;
        assert_eq!(u16::from_be_bytes([l6_p[0], l6_p[1]]), 4000);
        assert_eq!(u16::from_be_bytes([l6_p[2], l6_p[3]]), 50);
        assert_eq!(u16::from_be_bytes([l6_p[4], l6_p[5]]), 3980);
        assert_eq!(u16::from_be_bytes([l6_p[6], l6_p[7]]), 250);

        // Verify downstream pipeline integration:
        // (a) Core 1A composer gets 10->12-bit identity Q13 slope 1 << 13
        let mut comp = ComposerRegIpcore::default();
        let el_active = synthesize_composer(&parsed, 3840, 2160, false, &mut comp).unwrap();
        assert!(!el_active);
        assert_eq!(comp.coefficient_log2_denominator, 13);
        assert_eq!(comp.bl_coefficient_y[0][1], 1 << 13);

        // (b) TV-LED output DM + md_reg3 keeps L1 leading and zero unsolicited L254
        let mut out_dm = DmData::default();
        build_output_dm(Some(&parsed.dm), &mut out_dm);
        assert_eq!(out_dm.num_ext_blocks, 4);
        assert_eq!(out_dm.ext_blocks[0].level, 1);
        let mut dm_wire = [0u8; 509];
        let dm_len = dm_to_bytes(&out_dm, &mut dm_wire).unwrap();
        let mut md_reg = MdRegIpcore3::default();
        pack_md_core3(&dm_wire[..dm_len], &mut md_reg).unwrap();
        assert_eq!(md_reg.raw_metadata[16], 0x0001_0102);

        // (c) extract_trim_params for 867-nit LG OLED (3030) picks the 1000-nit (3079) L2 block
        let trim_lg = extract_trim_params(Some(&parsed.dm), 3030);
        assert!(trim_lg.has_trim);
        let l2_1 = &parsed.dm.ext_blocks[2].payload;
        assert_eq!(u16::from_be_bytes([l2_1[0], l2_1[1]]), PQ12_1000_NITS);
        assert_eq!(trim_lg.trim_slope, u16::from_be_bytes([l2_1[2], l2_1[3]]));
        assert_eq!(trim_lg.trim_offset, u16::from_be_bytes([l2_1[4], l2_1[5]]));
        assert_eq!(trim_lg.trim_power, u16::from_be_bytes([l2_1[6], l2_1[7]]));

        // (d) Coincidental 00 00 03 EPB round-trip test
        let tricky = [0x00u8, 0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x02, 0x80];
        let mut esc = [0u8; 32];
        let esc_n = insert_emulation(&tricky, &mut esc).unwrap();
        let mut unesc = [0u8; 32];
        let unesc_n = strip_emulation(&esc[..esc_n], &mut unesc).unwrap();
        assert_eq!(&unesc[..unesc_n], &tricky);

        // (e) End-to-end 27-byte VSIF -> P8.1 RPU -> strict parse_rpu
        let mut vsif = [0u8; VSIF27_LEN];
        pack_vsif27(&md, &mut vsif);
        let vsif_md = parse_vsif27(&vsif).unwrap();
        let mut vsif_rpu = [0u8; MAX_P81_RPU_BYTES];
        let mut ctx_vsif = Hdr10PlusCtx::new();
        let vsif_len = hdr10plus_to_rpu(Some(&mut ctx_vsif), &vsif_md, &mut vsif_rpu).unwrap();
        let parsed_vsif_rpu = parse_rpu(&vsif_rpu[..vsif_len], ParseOptions::STRICT).unwrap();
        assert!(parsed_vsif_rpu.crc32_valid);
        assert_eq!(parsed_vsif_rpu.dm.num_ext_blocks, 3); // L1 + 2x L2 (has_mdcv/has_cll=false)

        // (f) Short buffer check
        let mut tiny = [0u8; 10];
        assert_eq!(hdr10plus_to_rpu(None, &md, &mut tiny), Err(Error::InvalidArgs));
    }
}
