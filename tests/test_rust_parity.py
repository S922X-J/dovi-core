# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Bit-exact differential parity tests between C11 libdovi_clean and Rust dovi-core."""

import ctypes
import platform
import random
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.test_clean_dovi import (
    DoviDmLut,
    DoviRpuParsed,
    DoviVsvdbInfo,
    FEL_VECTOR_PATH,
    SHLIB_PATH,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RUST_DIR = REPO_ROOT / "rust" / "dovi-core"
RUST_EXT = "dylib" if platform.system() == "Darwin" else "so"
RUST_SHLIB_PATH = RUST_DIR / "target" / "release" / f"libdovi_core.{RUST_EXT}"


class DoviTrimParams(ctypes.Structure):
    _fields_ = [
        ("src_min_pq", ctypes.c_uint16),
        ("src_max_pq", ctypes.c_uint16),
        ("src_avg_pq", ctypes.c_uint16),
        ("trim_slope", ctypes.c_uint16),
        ("trim_offset", ctypes.c_uint16),
        ("trim_power", ctypes.c_uint16),
        ("trim_chroma_wt", ctypes.c_uint16),
        ("trim_sat_gain", ctypes.c_uint16),
        ("has_trim", ctypes.c_bool),
    ]


class DoviVsifParam(ctypes.Structure):
    _fields_ = [
        ("lowlatency", ctypes.c_int),
        ("backlight_ctrl_md_present", ctypes.c_int),
        ("src_dm_version", ctypes.c_int),
        ("eff_tmax_pq", ctypes.c_int),
        ("dolby_vision_signal", ctypes.c_int),
        ("auxi_md_present", ctypes.c_int),
        ("l11_md_present", ctypes.c_int),
        ("auxi_runmode", ctypes.c_uint8),
        ("auxi_runversion", ctypes.c_uint8),
        ("auxi_debug0", ctypes.c_uint8),
        ("content_type", ctypes.c_uint8),
        ("intended_white_point", ctypes.c_uint8),
        ("l11_byte2", ctypes.c_uint8),
        ("l11_byte3", ctypes.c_uint8),
        ("bt2020_container", ctypes.c_int),
    ]


class RustRpuSummary(ctypes.Structure):
    _fields_ = [
        ("rpu_type", ctypes.c_uint8),
        ("vdr_rpu_profile", ctypes.c_uint8),
        ("vdr_rpu_level", ctypes.c_uint8),
        ("bl_bit_depth_minus8", ctypes.c_uint8),
        ("el_bit_depth_minus8", ctypes.c_uint8),
        ("vdr_bit_depth_minus8", ctypes.c_uint8),
        ("disable_residual_flag", ctypes.c_uint8),
        ("mel_detected", ctypes.c_uint8),
        ("has_mapping", ctypes.c_uint8),
        ("has_dm", ctypes.c_uint8),
        ("crc32_valid", ctypes.c_uint8),
        ("signal_color_space", ctypes.c_uint8),
        ("rpu_format", ctypes.c_uint16),
        ("source_min_pq", ctypes.c_uint16),
        ("source_max_pq", ctypes.c_uint16),
        ("num_ext_blocks", ctypes.c_uint32),
        ("crc32_stored", ctypes.c_uint32),
        ("crc32_computed", ctypes.c_uint32),
        ("dm_bytes_len", ctypes.c_uint32),
    ]


class TestRustParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not SHLIB_PATH.exists():
            subprocess.run(["make", "all"], cwd=REPO_ROOT, check=True)
        if not RUST_SHLIB_PATH.exists():
            cargo = shutil.which("cargo")
            if not cargo:
                raise unittest.SkipTest("cargo not on PATH; run inside nix develop")
            subprocess.run(
                [cargo, "build", "--release", "--manifest-path", str(RUST_DIR / "Cargo.toml")],
                cwd=REPO_ROOT,
                check=True,
            )

        cls.clib = ctypes.CDLL(str(SHLIB_PATH))
        cls.rlib = ctypes.CDLL(str(RUST_SHLIB_PATH))

        # C signatures
        cls.clib.dovi_rpu_crc32.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
        cls.clib.dovi_rpu_crc32.restype = ctypes.c_uint32
        cls.clib.dovi_rpu_strip_emulation.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t
        ]
        cls.clib.dovi_rpu_strip_emulation.restype = ctypes.c_int
        cls.clib.dovi_rpu_parse.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.POINTER(DoviRpuParsed)
        ]
        cls.clib.dovi_rpu_parse.restype = ctypes.c_int
        cls.clib.dovi_rpu_to_dm_bytes.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        cls.clib.dovi_rpu_to_dm_bytes.restype = ctypes.c_int
        cls.clib.dovi_pq12_to_l.argtypes = [ctypes.c_uint16]
        cls.clib.dovi_pq12_to_l.restype = ctypes.c_uint32
        cls.clib.dovi_l_to_pq12.argtypes = [ctypes.c_uint32]
        cls.clib.dovi_l_to_pq12.restype = ctypes.c_uint16
        cls.clib.dovi_parse_vsvdb.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviVsvdbInfo)
        ]
        cls.clib.dovi_parse_vsvdb.restype = ctypes.c_int
        cls.clib.dovi_build_vsif.argtypes = [
            ctypes.POINTER(DoviVsvdbInfo), ctypes.POINTER(DoviVsifParam), ctypes.c_void_p, ctypes.c_size_t
        ]
        cls.clib.dovi_build_vsif.restype = ctypes.c_int
        cls.clib.dovi_fill_tm_lut_ext.argtypes = [
            ctypes.POINTER(DoviTrimParams), ctypes.c_uint16, ctypes.c_uint16, ctypes.POINTER(DoviDmLut)
        ]
        cls.clib.dovi_fill_g2l_lut.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint32)]
        cls.clib.dovi_vsem_pack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.clib.dovi_vsem_pack.restype = ctypes.c_int
        cls.clib.dovi_vsem_unpack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.clib.dovi_vsem_unpack.restype = ctypes.c_int

        # Rust FFI signatures
        cls.rlib.dovi_rs_crc32.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
        cls.rlib.dovi_rs_crc32.restype = ctypes.c_uint32
        cls.rlib.dovi_rs_strip_emulation.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t
        ]
        cls.rlib.dovi_rs_strip_emulation.restype = ctypes.c_int
        cls.rlib.dovi_rs_parse_rpu_summary.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32,
            ctypes.POINTER(RustRpuSummary), ctypes.c_void_p, ctypes.c_size_t,
        ]
        cls.rlib.dovi_rs_parse_rpu_summary.restype = ctypes.c_int
        cls.rlib.dovi_rs_pq12_to_l.argtypes = [ctypes.c_uint16]
        cls.rlib.dovi_rs_pq12_to_l.restype = ctypes.c_uint32
        cls.rlib.dovi_rs_l_to_pq12.argtypes = [ctypes.c_uint32]
        cls.rlib.dovi_rs_l_to_pq12.restype = ctypes.c_uint16
        cls.rlib.dovi_rs_parse_vsvdb.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviVsvdbInfo)
        ]
        cls.rlib.dovi_rs_parse_vsvdb.restype = ctypes.c_int
        cls.rlib.dovi_rs_build_vsif.argtypes = [
            ctypes.POINTER(DoviVsvdbInfo), ctypes.POINTER(DoviVsifParam), ctypes.c_void_p, ctypes.c_size_t
        ]
        cls.rlib.dovi_rs_build_vsif.restype = ctypes.c_int
        cls.rlib.dovi_rs_fill_tm_lut_ext.argtypes = [
            ctypes.POINTER(DoviTrimParams), ctypes.c_uint16, ctypes.c_uint16, ctypes.POINTER(DoviDmLut)
        ]
        cls.rlib.dovi_rs_fill_g2l_lut.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
        cls.rlib.dovi_rs_vsem_pack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.rlib.dovi_rs_vsem_pack.restype = ctypes.c_int
        cls.rlib.dovi_rs_vsem_unpack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.rlib.dovi_rs_vsem_unpack.restype = ctypes.c_int

    def test_pq12_exhaustive_4096_parity(self) -> None:
        for pq in range(4096):
            cl = self.clib.dovi_pq12_to_l(pq)
            rl = self.rlib.dovi_rs_pq12_to_l(pq)
            self.assertEqual(rl, cl, f"pq12_to_l mismatch at pq={pq}")
            self.assertEqual(
                self.rlib.dovi_rs_l_to_pq12(cl),
                self.clib.dovi_l_to_pq12(cl),
                f"l_to_pq12 mismatch at l={cl}",
            )

    def test_g2l_lut_parity(self) -> None:
        for mode in (0, 1, 2):
            c_arr = (ctypes.c_uint32 * 256)()
            r_arr = (ctypes.c_uint32 * 256)()
            self.clib.dovi_fill_g2l_lut(mode, c_arr)
            self.rlib.dovi_rs_fill_g2l_lut(mode, r_arr)
            self.assertEqual(bytes(r_arr), bytes(c_arr), f"g2l mode={mode} mismatch")

    def test_tm_lut_ext_10000_case_differential_sweep(self) -> None:
        rng = random.Random(20261211)
        c_lut = DoviDmLut()
        r_lut = DoviDmLut()
        for i in range(10_000):
            smin = rng.randint(0, 2000)
            smax = rng.randint(0, 4095)
            tmin = rng.randint(0, 1500)
            tmax = rng.randint(0, 4095)
            trim = DoviTrimParams(
                src_min_pq=smin,
                src_max_pq=smax,
                src_avg_pq=rng.randint(0, 4095),
                trim_slope=rng.randint(0, 4095),
                trim_offset=rng.randint(0, 4095),
                trim_power=rng.randint(0, 4095),
                trim_chroma_wt=rng.randint(0, 4095),
                trim_sat_gain=rng.randint(0, 4095),
                has_trim=bool(rng.getrandbits(1)),
            )
            self.clib.dovi_fill_tm_lut_ext(ctypes.byref(trim), tmin, tmax, ctypes.byref(c_lut))
            self.rlib.dovi_rs_fill_tm_lut_ext(ctypes.byref(trim), tmin, tmax, ctypes.byref(r_lut))
            self.assertEqual(bytes(r_lut), bytes(c_lut), f"TM-LUT mismatch at iter={i}")

    def test_vsvdb_and_vsif_parity(self) -> None:
        vectors = [
            bytes.fromhex("eb0146d000480a7e86607694"),  # Live LG OLED v2 12B
            bytes.fromhex("eb0146d00045027a5c80a835"),  # v2 12B alt
            bytes.fromhex("eb0146d000294420193060a8"),  # v1 12B LL
            bytes.fromhex("ee0146d00025321400b44e2cc4220c"),  # v1 15B
            bytes.fromhex("f50146d00005aa90504499b03322115544332010c000"),  # v0 22B
            bytes.fromhex("eb0146d000ff"),  # truncated/invalid
        ]
        for vec in vectors:
            cv = DoviVsvdbInfo()
            rv = DoviVsvdbInfo()
            buf = (ctypes.c_uint8 * len(vec))(*vec)
            crc_c = self.clib.dovi_parse_vsvdb(buf, len(vec), ctypes.byref(cv))
            crc_r = self.rlib.dovi_rs_parse_vsvdb(buf, len(vec), ctypes.byref(rv))
            self.assertEqual(crc_r, crc_c)
            self.assertEqual(bytes(rv), bytes(cv))

            if crc_c == 0:
                for ll in (False, True):
                    param = DoviVsifParam(
                        dolby_vision_signal=1,
                        lowlatency=ll,
                        backlight_ctrl_md_present=True,
                        eff_tmax_pq=3079,
                        auxi_md_present=True,
                        auxi_runmode=1,
                        auxi_runversion=2,
                        auxi_debug0=3,
                        l11_md_present=True,
                        content_type=4,
                        intended_white_point=5,
                        l11_byte2=6,
                        l11_byte3=7,
                        src_dm_version=4,
                    )
                    c_pkt = (ctypes.c_uint8 * 32)()
                    r_pkt = (ctypes.c_uint8 * 32)()
                    cn = self.clib.dovi_build_vsif(ctypes.byref(cv), ctypes.byref(param), c_pkt, 32)
                    rn = self.rlib.dovi_rs_build_vsif(ctypes.byref(rv), ctypes.byref(param), r_pkt, 32)
                    self.assertEqual(rn, cn)
                    self.assertEqual(bytes(r_pkt[:rn]), bytes(c_pkt[:cn]))

    def test_vsem_pack_unpack_parity(self) -> None:
        rng = random.Random(99)
        for length in (6, 21, 71, 140, 512):
            payload = bytes(rng.getrandbits(8) for _ in range(length))
            pbuf = (ctypes.c_uint8 * length)(*payload)
            c_emp = (ctypes.c_uint8 * 1024)()
            r_emp = (ctypes.c_uint8 * 1024)()
            cn = self.clib.dovi_vsem_pack(pbuf, length, c_emp, 1024)
            rn = self.rlib.dovi_rs_vsem_pack(pbuf, length, r_emp, 1024)
            self.assertEqual(rn, cn)
            self.assertEqual(bytes(r_emp[:rn]), bytes(c_emp[:cn]))

            c_ds = (ctypes.c_uint8 * 1024)()
            r_ds = (ctypes.c_uint8 * 1024)()
            cu = self.clib.dovi_vsem_unpack(c_emp, cn, c_ds, 1024)
            ru = self.rlib.dovi_rs_vsem_unpack(r_emp, rn, r_ds, 1024)
            self.assertEqual(ru, cu)
            self.assertEqual(bytes(r_ds[:ru]), payload)

    def test_profile7_fel_rpu_and_fuzz_parity(self) -> None:
        if not FEL_VECTOR_PATH.exists():
            self.skipTest("retained FEL RPU vector not present")
        raw = FEL_VECTOR_PATH.read_bytes()
        buf = (ctypes.c_uint8 * len(raw))(*raw)

        c_parsed = DoviRpuParsed()
        c_dm = (ctypes.c_uint8 * 512)()
        r_sum = RustRpuSummary()
        r_dm = (ctypes.c_uint8 * 512)()

        crc_c = self.clib.dovi_rpu_parse(None, buf, len(raw), 3, ctypes.byref(c_parsed))
        c_dm_len = self.clib.dovi_rpu_to_dm_bytes(ctypes.byref(c_parsed.dm), c_dm, 512)
        crc_r = self.rlib.dovi_rs_parse_rpu_summary(buf, len(raw), 3, ctypes.byref(r_sum), r_dm, 512)

        self.assertEqual(crc_c, 0)
        self.assertEqual(crc_r, 0)
        self.assertEqual(r_sum.rpu_type, c_parsed.header.rpu_type)
        self.assertEqual(r_sum.rpu_format, c_parsed.header.rpu_format)
        self.assertEqual(r_sum.vdr_rpu_profile, c_parsed.header.vdr_rpu_profile)
        self.assertEqual(r_sum.vdr_rpu_level, c_parsed.header.vdr_rpu_level)
        self.assertEqual(r_sum.bl_bit_depth_minus8, c_parsed.header.bl_bit_depth_minus8)
        self.assertEqual(r_sum.el_bit_depth_minus8, c_parsed.header.el_bit_depth_minus8)
        self.assertEqual(r_sum.vdr_bit_depth_minus8, c_parsed.header.vdr_bit_depth_minus8)
        self.assertEqual(bool(r_sum.disable_residual_flag), c_parsed.header.disable_residual_flag)
        self.assertEqual(bool(r_sum.mel_detected), c_parsed.mel_detected)
        self.assertEqual(r_sum.crc32_stored, c_parsed.crc32_stored)
        self.assertEqual(r_sum.crc32_computed, c_parsed.crc32_computed)
        self.assertEqual(r_sum.source_min_pq, c_parsed.dm.source_min_pq)
        self.assertEqual(r_sum.source_max_pq, c_parsed.dm.source_max_pq)
        self.assertEqual(r_sum.num_ext_blocks, c_parsed.dm.num_ext_blocks)
        self.assertEqual(r_sum.dm_bytes_len, c_dm_len)
        self.assertEqual(bytes(r_dm[: r_sum.dm_bytes_len]), bytes(c_dm[:c_dm_len]))

        # Every truncated prefix & 200 random mutated inputs must match error codes
        rng = random.Random(1337)
        for cut in range(len(raw)):
            sub = (ctypes.c_uint8 * max(1, cut))(*raw[:cut])
            ec = self.clib.dovi_rpu_parse(None, sub, cut, 3, ctypes.byref(c_parsed))
            er = self.rlib.dovi_rs_parse_rpu_summary(sub, cut, 3, ctypes.byref(r_sum), r_dm, 512)
            self.assertEqual(er, ec, f"truncation rc mismatch at len={cut}")

        for trial in range(200):
            mut = bytearray(raw)
            pos = rng.randint(0, len(mut) - 1)
            mut[pos] ^= rng.randint(1, 255)
            mb = (ctypes.c_uint8 * len(mut))(*mut)
            ec = self.clib.dovi_rpu_parse(None, mb, len(mut), 3, ctypes.byref(c_parsed))
            er = self.rlib.dovi_rs_parse_rpu_summary(mb, len(mut), 3, ctypes.byref(r_sum), r_dm, 512)
            self.assertEqual(er, ec, f"mutation rc mismatch at trial={trial} pos={pos}")


if __name__ == "__main__":
    unittest.main()
