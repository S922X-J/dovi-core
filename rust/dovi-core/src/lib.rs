// SPDX-License-Identifier: GPL-2.0-only OR MIT
//! Clean-room `#![no_std]` Dolby Vision core engine.
//!
//! Zero external dependencies and zero heap allocation (`no_std`, no `alloc`),
//! designed to run identically in userspace or kernel-space (`rust/kernel`) and
//! verified bit-for-bit against the clean-room C11 reference library.

#![cfg_attr(not(any(test, feature = "std")), no_std)]

pub mod bitstream;
pub mod crc32;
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
    use crate::rpu::{dm_to_bytes, parse_rpu, ParseOptions, RpuParser};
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
    fn sample_p7_fel_rpu() -> std::vec::Vec<u8> {
        let path = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../artifacts/dovi-ko-reverse-eng-fmw/oracle/derivatives/resume-20261014/first-candidate.bin"
        );
        std::fs::read(path).expect("retained sample Profile 7 FEL RPU vector should exist")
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
        let raw = sample_p7_fel_rpu();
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

        let param = VsifParam {
            dolby_vision_signal: 1,
            lowlatency: 1,
            eff_tmax_pq: 3079,
            src_dm_version: 4,
            ..VsifParam::default()
        };
        let mut pkt = [0u8; 32];
        let n = build_vsif(Some(&v), &param, &mut pkt).unwrap();
        assert_eq!(n, 31);
        let sum: u8 = pkt[..n].iter().fold(0u8, |acc, &b| acc.wrapping_add(b));
        assert_eq!(sum, 0, "InfoFrame checksum must sum to 0 mod 256");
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

        // Smoke test extract_trim_params on real RPU
        let raw = sample_p7_fel_rpu();
        let rpu = parse_rpu(&raw, ParseOptions::STRICT).unwrap();
        let extracted = extract_trim_params(Some(&rpu.dm), 3079);
        assert!(extracted.src_max_pq >= extracted.src_min_pq);
    }
}
