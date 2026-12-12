# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Bit-exact differential parity tests between C11 libdovi_clean and Rust dovi-core."""

import ctypes
import os
import platform
import random
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.test_clean_dovi import (
    DoviCompCfg,
    DoviComposerReg,
    DoviCtrlInput,
    DoviDmData,
    DoviDmLut,
    DoviDmReg1,
    DoviDmReg2,
    DoviDmReg3,
    DoviHdr10InfoFrame,
    DoviMdReg3,
    DoviRpuParsed,
    DoviVsvdbInfo,
    FEL_VECTOR_PATH,
    SHLIB_PATH,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RUST_DIR = REPO_ROOT / "rust" / "dovi-core"
RUST_EXT = "dylib" if platform.system() == "Darwin" else "so"
RUST_SHLIB_PATH = RUST_DIR / "target" / "release" / f"libdovi_core.{RUST_EXT}"


def _resolve_fel_vector() -> Path:
    if FEL_VECTOR_PATH.exists():
        return FEL_VECTOR_PATH
    git_file = REPO_ROOT / ".git"
    if git_file.is_file():
        text = git_file.read_text().strip()
        if text.startswith("gitdir:"):
            gitdir = Path(text.split(":", 1)[1].strip())
            # <main_repo>/.git/worktrees/<name> -> <main_repo>
            main_root = gitdir.parent.parent.parent
            cand = main_root / FEL_VECTOR_PATH.relative_to(REPO_ROOT)
            if cand.exists():
                return cand
    return FEL_VECTOR_PATH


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


class RustCore3Config(ctypes.Structure):
    _fields_ = [
        ("dm_reg3", DoviDmReg3),
        ("core3_op_mode", ctypes.c_int32),
        ("core3_diag_ctrl", ctypes.c_uint32),
        ("core3_bypass_omap", ctypes.c_bool),
        ("dovi_ll_enable", ctypes.c_bool),
    ]


class RustVppPostMatrix(ctypes.Structure):
    _fields_ = [
        ("coef00_01", ctypes.c_uint32),
        ("coef02_10", ctypes.c_uint32),
        ("coef11_12", ctypes.c_uint32),
        ("coef20_21", ctypes.c_uint32),
        ("coef22", ctypes.c_uint32),
        ("offset0_1", ctypes.c_uint32),
        ("offset2", ctypes.c_uint32),
        ("pre_offset0_1", ctypes.c_uint32),
        ("pre_offset2", ctypes.c_uint32),
        ("clip_bits", ctypes.c_uint32),
    ]


class DoviHdr10PlusMd(ctypes.Structure):
    _fields_ = [
        ("target_display_max_lum_0001", ctypes.c_uint32),
        ("maxscl_01", ctypes.c_uint32 * 3),
        ("avg_maxrgb_01", ctypes.c_uint32),
        ("num_dist", ctypes.c_uint8),
        ("dist_pct", ctypes.c_uint8 * 15),
        ("dist_val_01", ctypes.c_uint32 * 15),
        ("tone_mapping_flag", ctypes.c_bool),
        ("knee_x_12", ctypes.c_uint16),
        ("knee_y_12", ctypes.c_uint16),
        ("num_anchors", ctypes.c_uint8),
        ("anchors_10", ctypes.c_uint16 * 15),
        ("color_sat_flag", ctypes.c_bool),
        ("color_sat_weight", ctypes.c_uint8),
        ("has_mdcv", ctypes.c_bool),
        ("has_cll", ctypes.c_bool),
        ("source_min_pq", ctypes.c_uint16),
        ("source_max_pq", ctypes.c_uint16),
        ("max_cll", ctypes.c_uint16),
        ("max_fall", ctypes.c_uint16),
        ("min_lum_10000", ctypes.c_uint16),
        ("max_lum", ctypes.c_uint16),
    ]


class DoviHdr10PlusCtx(ctypes.Structure):
    _fields_ = [
        ("valid", ctypes.c_bool),
        ("prev_min_pq", ctypes.c_uint16),
        ("prev_max_pq", ctypes.c_uint16),
        ("prev_avg_pq", ctypes.c_uint16),
        ("ema_avg_pq", ctypes.c_uint16),
        ("ema_max_pq", ctypes.c_uint16),
        ("prev_num_anchors", ctypes.c_uint8),
        ("prev_anchors_10", ctypes.c_uint16 * 15),
    ]


class DoviCtrlOutputWithDiag(ctypes.Structure):
    _fields_ = [
        ("comp_reg", DoviComposerReg),
        ("dm_reg1", DoviDmReg1),
        ("dm_lut1", DoviDmLut),
        ("dm_reg2", DoviDmReg2),
        ("dm_lut2", DoviDmLut),
        ("dm_reg3", DoviDmReg3),
        ("md_reg3", DoviMdReg3),
        ("hdr_info", DoviHdr10InfoFrame),
        ("vsvdb", DoviVsvdbInfo),
        ("vsif_param", DoviVsifParam),
        ("core3_op_mode", ctypes.c_int),
        ("ctrl_data_type", ctypes.c_int),
        ("vsif_buf", ctypes.c_uint8 * 32),
        ("vsif_len", ctypes.c_uint32),
        ("dm_bytes", ctypes.c_uint8 * 512),
        ("dm_bytes_len", ctypes.c_uint32),
        ("dovi_ll_enable", ctypes.c_bool),
        ("el_active", ctypes.c_bool),
        ("core1_bypass_imap", ctypes.c_bool),
        ("core3_bypass_omap", ctypes.c_bool),
        ("core3_diag_ctrl", ctypes.c_uint32),
    ]


class TestRustParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        c_shlib = Path(os.environ.get("DOVI_CLEAN_SHLIB", str(SHLIB_PATH)))
        if not c_shlib.exists():
            subprocess.run(["make", "all"], cwd=REPO_ROOT, check=True)
        cargo = shutil.which("cargo")
        if cargo:
            subprocess.run(
                [cargo, "build", "--release", "--manifest-path", str(RUST_DIR / "Cargo.toml")],
                cwd=REPO_ROOT,
                check=True,
            )
        elif not RUST_SHLIB_PATH.exists():
            raise unittest.SkipTest("cargo not on PATH; run inside nix develop")

        cls.clib = ctypes.CDLL(str(c_shlib))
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
        cls.clib.dovi_fill_identity_lut.argtypes = [ctypes.POINTER(DoviDmLut)]
        cls.clib.dovi_build_hdr10_infoframe.argtypes = [
            ctypes.POINTER(DoviVsvdbInfo),
            ctypes.POINTER(DoviDmData),
            ctypes.c_void_p,
            ctypes.POINTER(DoviHdr10InfoFrame),
        ]
        cls.clib.dovi_build_hdr10_infoframe.restype = ctypes.c_int
        cls.clib.dovi_vsem_pack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.clib.dovi_vsem_pack.restype = ctypes.c_int
        cls.clib.dovi_vsem_unpack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.clib.dovi_vsem_unpack.restype = ctypes.c_int
        cls.clib.dovi_pack_md_core3.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviMdReg3)
        ]
        cls.clib.dovi_pack_md_core3.restype = ctypes.c_int
        cls.clib.dovi_rpu_to_comp_cfg.argtypes = [
            ctypes.POINTER(DoviRpuParsed), ctypes.POINTER(DoviCompCfg)
        ]
        cls.clib.dovi_rpu_to_comp_cfg.restype = ctypes.c_int
        cls.clib.dovi_pack_composer_regs.argtypes = [
            ctypes.POINTER(DoviCompCfg), ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(DoviComposerReg)
        ]
        cls.clib.dovi_pack_composer_regs.restype = ctypes.c_int
        cls.clib.dovi_control_path.argtypes = [
            ctypes.POINTER(DoviCtrlInput), ctypes.POINTER(DoviCtrlOutputWithDiag)
        ]
        cls.clib.dovi_control_path.restype = ctypes.c_int
        cls.has_c_output_dm = hasattr(cls.clib, "dovi_build_output_dm")
        cls.has_c_gate2 = cls.clib.dovi_pq12_to_l(20) == 0x000000A7
        cls.has_c_hdr10plus = hasattr(cls.clib, "dovi_hdr10plus_to_rpu")
        if cls.has_c_output_dm:
            cls.clib.dovi_build_output_dm.argtypes = [
                ctypes.POINTER(DoviDmData), ctypes.POINTER(DoviDmData)
            ]
            cls.clib.dovi_build_output_dm.restype = None
        if cls.has_c_hdr10plus:
            cls.clib.dovi_hdr10plus_ctx_init.argtypes = [ctypes.POINTER(DoviHdr10PlusCtx)]
            cls.clib.dovi_hdr10plus_ctx_init.restype = None
            cls.clib.dovi_hdr10plus_parse_t35.argtypes = [
                ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviHdr10PlusMd)
            ]
            cls.clib.dovi_hdr10plus_parse_t35.restype = ctypes.c_int
            cls.clib.dovi_hdr10plus_parse_vsif27.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(DoviHdr10PlusMd)
            ]
            cls.clib.dovi_hdr10plus_parse_vsif27.restype = ctypes.c_int
            cls.clib.dovi_hdr10plus_pack_vsif27.argtypes = [
                ctypes.POINTER(DoviHdr10PlusMd), ctypes.c_void_p
            ]
            cls.clib.dovi_hdr10plus_pack_vsif27.restype = ctypes.c_int
            cls.clib.dovi_hdr10plus_to_rpu.argtypes = [
                ctypes.POINTER(DoviHdr10PlusCtx),
                ctypes.POINTER(DoviHdr10PlusMd),
                ctypes.c_void_p,
                ctypes.c_size_t,
            ]
            cls.clib.dovi_hdr10plus_to_rpu.restype = ctypes.c_int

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
        cls.rlib.dovi_rs_fill_identity_lut.argtypes = [ctypes.POINTER(DoviDmLut)]
        cls.rlib.dovi_rs_synthesize_dm_reg1.argtypes = [
            ctypes.POINTER(DoviDmData), ctypes.c_int32, ctypes.POINTER(DoviDmReg1)
        ]
        cls.rlib.dovi_rs_synthesize_dm_reg1.restype = ctypes.c_int
        cls.rlib.dovi_rs_synthesize_dm_reg2.argtypes = [
            ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(DoviDmReg2)
        ]
        cls.rlib.dovi_rs_synthesize_dm_reg2.restype = ctypes.c_int
        cls.rlib.dovi_rs_synthesize_core3_vsvdb.argtypes = [
            ctypes.c_int32, ctypes.c_bool, ctypes.c_bool,
            ctypes.POINTER(DoviVsvdbInfo), ctypes.POINTER(RustCore3Config),
        ]
        cls.rlib.dovi_rs_synthesize_core3_vsvdb.restype = ctypes.c_int
        cls.rlib.dovi_rs_build_hdr10_infoframe.argtypes = [
            ctypes.POINTER(DoviDmData), ctypes.c_void_p, ctypes.POINTER(DoviHdr10InfoFrame)
        ]
        cls.rlib.dovi_rs_build_hdr10_infoframe.restype = ctypes.c_int
        cls.rlib.dovi_rs_vsem_pack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.rlib.dovi_rs_vsem_pack.restype = ctypes.c_int
        cls.rlib.dovi_rs_vsem_unpack.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.rlib.dovi_rs_vsem_unpack.restype = ctypes.c_int
        cls.rlib.dovi_rs_synthesize_core3.argtypes = [
            ctypes.c_int32, ctypes.c_bool, ctypes.c_bool, ctypes.POINTER(RustCore3Config)
        ]
        cls.rlib.dovi_rs_synthesize_core3.restype = ctypes.c_int
        cls.rlib.dovi_rs_synthesize_core3_tv_led_bypass.argtypes = [ctypes.POINTER(RustCore3Config)]
        cls.rlib.dovi_rs_synthesize_core3_tv_led_bypass.restype = ctypes.c_int
        cls.rlib.dovi_rs_build_output_dm.argtypes = [
            ctypes.POINTER(DoviDmData), ctypes.POINTER(DoviDmData)
        ]
        cls.rlib.dovi_rs_build_output_dm.restype = ctypes.c_int
        cls.rlib.dovi_rs_dm_to_bytes.argtypes = [
            ctypes.POINTER(DoviDmData), ctypes.c_void_p, ctypes.c_size_t
        ]
        cls.rlib.dovi_rs_dm_to_bytes.restype = ctypes.c_int
        cls.rlib.dovi_rs_pack_md_core3.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviMdReg3)
        ]
        cls.rlib.dovi_rs_pack_md_core3.restype = ctypes.c_int
        cls.rlib.dovi_rs_vpp_gbr_post_matrix.argtypes = [
            ctypes.POINTER(DoviDmReg3), ctypes.POINTER(RustVppPostMatrix)
        ]
        cls.rlib.dovi_rs_vpp_gbr_post_matrix.restype = ctypes.c_int
        cls.rlib.dovi_rs_rpu_to_comp_cfg.argtypes = [
            ctypes.POINTER(DoviRpuParsed), ctypes.POINTER(DoviCompCfg)
        ]
        cls.rlib.dovi_rs_rpu_to_comp_cfg.restype = ctypes.c_int
        cls.rlib.dovi_rs_pack_composer_regs.argtypes = [
            ctypes.POINTER(DoviCompCfg), ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(DoviComposerReg)
        ]
        cls.rlib.dovi_rs_pack_composer_regs.restype = ctypes.c_int
        cls.rlib.dovi_rs_synthesize_composer.argtypes = [
            ctypes.POINTER(DoviRpuParsed),
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_bool,
            ctypes.POINTER(DoviComposerReg),
            ctypes.POINTER(ctypes.c_bool),
        ]
        cls.rlib.dovi_rs_synthesize_composer.restype = ctypes.c_int
        cls.rlib.dovi_rs_hdr10plus_ctx_init.argtypes = [ctypes.POINTER(DoviHdr10PlusCtx)]
        cls.rlib.dovi_rs_hdr10plus_ctx_init.restype = None
        cls.rlib.dovi_rs_hdr10plus_parse_t35.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(DoviHdr10PlusMd)
        ]
        cls.rlib.dovi_rs_hdr10plus_parse_t35.restype = ctypes.c_int
        cls.rlib.dovi_rs_hdr10plus_parse_vsif27.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(DoviHdr10PlusMd)
        ]
        cls.rlib.dovi_rs_hdr10plus_parse_vsif27.restype = ctypes.c_int
        cls.rlib.dovi_rs_hdr10plus_pack_vsif27.argtypes = [
            ctypes.POINTER(DoviHdr10PlusMd), ctypes.c_void_p
        ]
        cls.rlib.dovi_rs_hdr10plus_pack_vsif27.restype = ctypes.c_int
        cls.rlib.dovi_rs_hdr10plus_to_rpu.argtypes = [
            ctypes.POINTER(DoviHdr10PlusCtx),
            ctypes.POINTER(DoviHdr10PlusMd),
            ctypes.c_void_p,
            ctypes.c_size_t,
        ]
        cls.rlib.dovi_rs_hdr10plus_to_rpu.restype = ctypes.c_int

    def test_pq12_exhaustive_4096_parity(self) -> None:
        self.assertEqual(self.rlib.dovi_rs_pq12_to_l(20), 0x000000A7)
        self.assertEqual(self.rlib.dovi_rs_pq12_to_l(3030), 0x0DFC4017)
        if not self.has_c_gate2:
            self.skipTest("updated Gate-2 1025-entry pq12_to_l not present in this libdovi_clean")
        for pq in range(4096):
            cl = self.clib.dovi_pq12_to_l(pq)
            rl = self.rlib.dovi_rs_pq12_to_l(pq)
            self.assertEqual(rl, cl, f"pq12_to_l mismatch at pq={pq}")
            self.assertEqual(
                self.rlib.dovi_rs_l_to_pq12(cl),
                self.clib.dovi_l_to_pq12(cl),
                f"l_to_pq12 mismatch at l={cl}",
            )

    def test_identity_lut_parity(self) -> None:
        r_lut = DoviDmLut()
        self.rlib.dovi_rs_fill_identity_lut(ctypes.byref(r_lut))
        self.assertEqual(r_lut.tm_lut_i[0], 0x00040000)
        self.assertEqual(r_lut.tm_lut_i[255], 0x07FC0FF0)
        if self.has_c_gate2:
            c_lut = DoviDmLut()
            self.clib.dovi_fill_identity_lut(ctypes.byref(c_lut))
            self.assertEqual(bytes(r_lut), bytes(c_lut))

    def test_g2l_lut_parity(self) -> None:
        for mode in (0, 1, 2):
            c_arr = (ctypes.c_uint32 * 256)()
            r_arr = (ctypes.c_uint32 * 256)()
            self.clib.dovi_fill_g2l_lut(mode, c_arr)
            self.rlib.dovi_rs_fill_g2l_lut(mode, r_arr)
            self.assertEqual(bytes(r_arr), bytes(c_arr), f"g2l mode={mode} mismatch")

    def test_tm_lut_ext_10000_case_differential_sweep(self) -> None:
        if not self.has_c_gate2:
            self.skipTest("updated Gate-2 identity tm_lut_i not present in this libdovi_clean")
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
            if self.has_c_gate2:
                self.assertEqual(bytes(rv), bytes(cv))

            if crc_c == 0:
                for ll in (False, True):
                    for bl_ctrl in (False, True):
                        param = DoviVsifParam(
                            dolby_vision_signal=1,
                            lowlatency=ll,
                            backlight_ctrl_md_present=bl_ctrl,
                            eff_tmax_pq=0x0BD6,
                            auxi_md_present=True,
                            auxi_runmode=1,
                            auxi_runversion=2,
                            auxi_debug0=3,
                            l11_md_present=True,
                            content_type=4,
                            intended_white_point=5,
                            l11_byte2=6,
                            l11_byte3=7,
                            src_dm_version=0,
                        )
                        c_pkt = (ctypes.c_uint8 * 32)()
                        r_pkt = (ctypes.c_uint8 * 32)()
                        cn = self.clib.dovi_build_vsif(ctypes.byref(cv), ctypes.byref(param), c_pkt, 32)
                        rn = self.rlib.dovi_rs_build_vsif(ctypes.byref(rv), ctypes.byref(param), r_pkt, 32)
                        self.assertEqual(rn, cn)
                        if rn == 31:
                            self.assertEqual(r_pkt[7], 0x03 if ll else 0x02)
                            if not bl_ctrl:
                                self.assertEqual(r_pkt[8], 0x60)
                                self.assertEqual(r_pkt[9], 0x00)
                            else:
                                self.assertEqual(r_pkt[8], 0xEB)
                                self.assertEqual(r_pkt[9], 0xD6)
                        if bl_ctrl or self.has_c_output_dm:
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
        fel_path = _resolve_fel_vector()
        if not fel_path.exists():
            self.skipTest("retained FEL RPU vector not present")
        raw = fel_path.read_bytes()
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

    def test_pack_md_core3_edge_and_random_parity(self) -> None:
        rng = random.Random(2026121101)
        c_md = DoviMdReg3()
        r_md = DoviMdReg3()

        # Edge lengths: 0, 1, 2, 3, 4, 5, 71, 78, 508, 509, 510, 512
        for length in (0, 1, 2, 3, 4, 5, 71, 78, 508, 509, 510, 512):
            payload = bytes(rng.getrandbits(8) for _ in range(length))
            pbuf = (ctypes.c_uint8 * max(1, length))(*payload) if length else None
            rc_c = self.clib.dovi_pack_md_core3(pbuf, length, ctypes.byref(c_md))
            rc_r = self.rlib.dovi_rs_pack_md_core3(pbuf, length, ctypes.byref(r_md))
            self.assertEqual(rc_r, rc_c, f"pack_md_core3 rc mismatch at len={length}")
            self.assertEqual(bytes(r_md), bytes(c_md), f"pack_md_core3 bytes mismatch at len={length}")

        # 500 randomized lengths in [1..509]
        for trial in range(500):
            length = rng.randint(1, 509)
            payload = bytes(rng.getrandbits(8) for _ in range(length))
            pbuf = (ctypes.c_uint8 * length)(*payload)
            rc_c = self.clib.dovi_pack_md_core3(pbuf, length, ctypes.byref(c_md))
            rc_r = self.rlib.dovi_rs_pack_md_core3(pbuf, length, ctypes.byref(r_md))
            self.assertEqual(rc_r, rc_c, f"random trial={trial} rc mismatch")
            self.assertEqual(bytes(r_md), bytes(c_md), f"random trial={trial} md_reg3 mismatch")

    def test_core3_modes_and_vpp_post_matrix_rust_ffi(self) -> None:
        cfg = RustCore3Config()

        # TV-LED mode 5 (v2.6 standard IPT OMap)
        self.assertEqual(self.rlib.dovi_rs_synthesize_core3(0, False, False, ctypes.byref(cfg)), 0)
        self.assertEqual(cfg.core3_op_mode, 5)
        self.assertEqual(cfg.core3_diag_ctrl, 0)
        self.assertFalse(cfg.core3_bypass_omap)
        self.assertFalse(cfg.dovi_ll_enable)
        self.assertEqual(cfg.dm_reg3.output_range1, 0x0000FFF0)
        self.assertEqual(cfg.dm_reg3.output_range2, 0)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg1, 0x06660666)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg5, 0x000CED65)

        # TV-LED mode 1 (legacy OMap bypass)
        self.assertEqual(self.rlib.dovi_rs_synthesize_core3_tv_led_bypass(ctypes.byref(cfg)), 0)
        self.assertEqual(cfg.core3_op_mode, 1)
        self.assertEqual(cfg.core3_diag_ctrl, 0)
        self.assertTrue(cfg.core3_bypass_omap)
        self.assertEqual(cfg.dm_reg3.ipt_scale, 0x00000FFF)
        self.assertEqual(cfg.dm_reg3.output_range1, 0)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg1, 0)

        # LLDV YUV422 + G12B VPP GBR->YUV post-matrix
        self.assertEqual(self.rlib.dovi_rs_synthesize_core3(3, True, False, ctypes.byref(cfg)), 0)
        self.assertEqual(cfg.core3_op_mode, 2)
        self.assertEqual(cfg.core3_diag_ctrl, 0x20)
        self.assertTrue(cfg.dovi_ll_enable)
        self.assertEqual(cfg.dm_reg3.output_range1, 0x00010000)
        vpp = RustVppPostMatrix()
        self.assertEqual(self.rlib.dovi_rs_vpp_gbr_post_matrix(ctypes.byref(cfg.dm_reg3), ctypes.byref(vpp)), 0)
        self.assertEqual(vpp.coef00_01, 0x094800D0)
        self.assertEqual(vpp.coef02_10, 0x03981AF4)
        self.assertEqual(vpp.coef11_12, 0x07001E0C)
        self.assertEqual(vpp.coef20_21, 0x19901F70)
        self.assertEqual(vpp.coef22, 0x00000700)
        self.assertEqual(vpp.offset0_1, 0x0FD80000)
        self.assertEqual(vpp.clip_bits, 0x00000040)

        # LLDV RGB444
        self.assertEqual(self.rlib.dovi_rs_synthesize_core3(0, True, True, ctypes.byref(cfg)), 0)
        self.assertEqual(cfg.core3_op_mode, 2)
        self.assertEqual(cfg.core3_diag_ctrl, 0x03)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg1, 0x00000001)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg3, 0x00000001)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_coeff_reg5, 0x00000001)
        self.assertEqual(cfg.dm_reg3.rgb2yuv_off0, 0)

        # HDR10 & SDR8 & SDR10
        for fmt, exp_mode in ((1, 2), (2, 4), (8, 3)):
            self.assertEqual(self.rlib.dovi_rs_synthesize_core3(fmt, False, False, ctypes.byref(cfg)), 0)
            self.assertEqual(cfg.core3_op_mode, exp_mode)
            self.assertEqual(cfg.core3_diag_ctrl, 0)
            self.assertEqual(cfg.dm_reg3.output_range1, 0x00010000)

    def _assert_dm_equal(self, r_dm: DoviDmData, c_dm: DoviDmData, ctx: str) -> None:
        for field in (
            "affected_dm_metadata_id",
            "current_dm_metadata_id",
            "scene_refresh_flag",
            "signal_eotf",
            "signal_eotf_param0",
            "signal_eotf_param1",
            "signal_eotf_param2",
            "signal_bit_depth",
            "signal_color_space",
            "signal_chroma_format",
            "signal_full_range_flag",
            "source_min_pq",
            "source_max_pq",
            "source_diagonal",
            "num_ext_blocks",
        ):
            self.assertEqual(getattr(r_dm, field), getattr(c_dm, field), f"{ctx}: {field}")
        self.assertEqual(list(r_dm.ycc_to_rgb_coef), list(c_dm.ycc_to_rgb_coef), f"{ctx}: ycc_to_rgb_coef")
        self.assertEqual(list(r_dm.ycc_to_rgb_offset), list(c_dm.ycc_to_rgb_offset), f"{ctx}: ycc_to_rgb_offset")
        self.assertEqual(list(r_dm.rgb_to_lms_coef), list(c_dm.rgb_to_lms_coef), f"{ctx}: rgb_to_lms_coef")
        for bi in range(c_dm.num_ext_blocks):
            rb = r_dm.ext_blocks[bi]
            cb = c_dm.ext_blocks[bi]
            self.assertEqual(rb.level, cb.level, f"{ctx}: ext[{bi}].level")
            self.assertEqual(rb.length, cb.length, f"{ctx}: ext[{bi}].length")
            self.assertEqual(bytes(rb.payload[: cb.length]), bytes(cb.payload[: cb.length]), f"{ctx}: ext[{bi}].payload")

    def test_core3_and_output_dm_c_differential_parity(self) -> None:
        if not self.has_c_gate2:
            self.skipTest("updated Gate-2 C control path not present in this libdovi_clean")

        vsvdb = bytes.fromhex("eb0146d000480a7e86607694")
        vsvdb_arr = (ctypes.c_uint8 * len(vsvdb))(*vsvdb)

        # 1. Exhaustive Core 3 mode matrix parity against C dovi_control_path
        #    covering rpu=None, synthetic Profile 5 IPT RPU, and retained Profile 7 FEL RPU
        rpu_cases: list[tuple[str, object]] = [("no-rpu", None)]

        p5_rpu = DoviRpuParsed()
        p5_rpu.has_dm = True
        p5_rpu.dm.signal_color_space = 2  # IPT
        p5_rpu.dm.signal_bit_depth = 10
        p5_rpu.dm.signal_full_range_flag = 1
        p5_rpu.dm.source_min_pq = 20
        p5_rpu.dm.source_max_pq = 3079
        rpu_cases.append(("profile5-ipt", p5_rpu))

        fel_path = _resolve_fel_vector()
        if fel_path.exists():
            raw = fel_path.read_bytes()
            fbuf = (ctypes.c_uint8 * len(raw))(*raw)
            fel_rpu = DoviRpuParsed()
            self.assertEqual(self.clib.dovi_rpu_parse(None, fbuf, len(raw), 3, ctypes.byref(fel_rpu)), 0)
            rpu_cases.append(("profile7-fel", fel_rpu))

        modes = [
            # (dst_format, use_ll_flag, ll_rgb_desired, label)
            (0, False, False, "TV-LED mode=5"),
            (3, True, False, "LLDV YUV422"),
            (0, True, False, "DOVI+use_ll YUV422"),
            (3, True, True, "LLDV RGB444"),
            (0, True, True, "DOVI+use_ll RGB444"),
            (1, False, False, "HDR10 mode=2"),
            (2, False, False, "SDR8 mode=4"),
            (8, False, False, "SDR10 mode=3"),
            (6, False, False, "SDR_2020 -> SDR8"),
        ]
        for rpu_tag, rpu_obj in rpu_cases:
            for dst_fmt, use_ll, ll_rgb, label in modes:
                tag = f"{rpu_tag}/{label}"
                cin = DoviCtrlInput(
                    src_format=0,
                    dst_format=dst_fmt,
                    video_width=3840,
                    video_height=2160,
                    vout_width=3840,
                    vout_height=2160,
                    use_ll_flag=use_ll,
                    ll_rgb_desired=ll_rgb,
                    el_enabled=(rpu_tag == "profile7-fel"),
                    el_halfsize=(rpu_tag == "profile7-fel"),
                    dovi2hdr10_nomapping=False,
                    rpu=ctypes.pointer(rpu_obj) if rpu_obj is not None else None,
                    hdr10_in=None,
                    vsvdb=vsvdb_arr,
                    vsvdb_len=len(vsvdb),
                    osd_width=1920,
                    osd_height=1080,
                )
                cout = DoviCtrlOutputWithDiag()
                rc_c = self.clib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout))
                self.assertEqual(rc_c, 0, f"{tag}: C dovi_control_path failed")

                rcfg = RustCore3Config()
                rc_r = self.rlib.dovi_rs_synthesize_core3_vsvdb(
                    dst_fmt, use_ll, ll_rgb, ctypes.byref(cout.vsvdb), ctypes.byref(rcfg)
                )
                self.assertEqual(rc_r, 0)
                self.assertEqual(rcfg.core3_op_mode, cout.core3_op_mode, f"{tag}: core3_op_mode")
                self.assertEqual(rcfg.core3_diag_ctrl, cout.core3_diag_ctrl, f"{tag}: core3_diag_ctrl")
                self.assertEqual(rcfg.core3_bypass_omap, cout.core3_bypass_omap, f"{tag}: core3_bypass_omap")
                self.assertEqual(rcfg.dovi_ll_enable, cout.dovi_ll_enable, f"{tag}: dovi_ll_enable")
                self.assertEqual(bytes(rcfg.dm_reg3), bytes(cout.dm_reg3), f"{tag}: dm_reg3 bytes mismatch")

                # Verify Core 1A dm_reg1 and Core 2A dm_reg2 parity
                rdm1 = DoviDmReg1()
                in_dm_ptr = ctypes.byref(rpu_obj.dm) if (rpu_obj is not None and rpu_obj.has_dm) else None
                self.assertEqual(self.rlib.dovi_rs_synthesize_dm_reg1(in_dm_ptr, 0, ctypes.byref(rdm1)), 0)
                self.assertEqual(bytes(rdm1), bytes(cout.dm_reg1), f"{tag}: dm_reg1 bytes mismatch")

                rdm2 = DoviDmReg2()
                self.assertEqual(self.rlib.dovi_rs_synthesize_dm_reg2(1920, 1080, ctypes.byref(rdm2)), 0)
                self.assertEqual(bytes(rdm2), bytes(cout.dm_reg2), f"{tag}: dm_reg2 bytes mismatch")

                # For HDR10, verify CTA-861.3 InfoFrame (BT.2020 + D65 primaries, no VSVDB override)
                if dst_fmt == 1:
                    rhdr = DoviHdr10InfoFrame()
                    self.assertEqual(
                        self.rlib.dovi_rs_build_hdr10_infoframe(in_dm_ptr, None, ctypes.byref(rhdr)), 0
                    )
                    self.assertEqual(bytes(rhdr), bytes(cout.hdr_info), f"{tag}: hdr_info mismatch")

                # For DV modes, verify VSIF PB4..PB6 (src_dm_version=0, eff_tmax_pq=0) parity
                if dst_fmt in (0, 3):
                    r_vsif = (ctypes.c_uint8 * 32)()
                    r_vlen = self.rlib.dovi_rs_build_vsif(
                        ctypes.byref(cout.vsvdb), ctypes.byref(cout.vsif_param), r_vsif, 32
                    )
                    self.assertEqual(r_vlen, cout.vsif_len, f"{tag}: vsif_len")
                    self.assertEqual(
                        bytes(r_vsif[:r_vlen]), bytes(cout.vsif_buf[: cout.vsif_len]), f"{tag}: vsif_buf"
                    )
                    self.assertEqual(cout.vsif_buf[7], 0x03 if cout.dovi_ll_enable else 0x02, f"{tag}: PB4")
                    self.assertEqual(cout.vsif_buf[8] & 0x8F, 0x00, f"{tag}: PB5 backlight/eff_tmax_pq")
                    self.assertEqual(cout.vsif_buf[9], 0x00, f"{tag}: PB6")

                # For TV-LED, verify synthesized output IPT DM + md_reg3 parity across all RPU inputs
                if dst_fmt == 0 and not use_ll:
                    rdm = DoviDmData()
                    in_dm_ptr = ctypes.byref(rpu_obj.dm) if (rpu_obj is not None and rpu_obj.has_dm) else None
                    self.assertEqual(self.rlib.dovi_rs_build_output_dm(in_dm_ptr, ctypes.byref(rdm)), 0)
                    rdm_bytes = (ctypes.c_uint8 * 512)()
                    rlen = self.rlib.dovi_rs_dm_to_bytes(ctypes.byref(rdm), rdm_bytes, 512)
                    self.assertEqual(rlen, cout.dm_bytes_len, f"{tag}: dm_bytes_len")
                    self.assertEqual(
                        bytes(rdm_bytes[:rlen]),
                        bytes(cout.dm_bytes[: cout.dm_bytes_len]),
                        f"{tag}: dm_bytes",
                    )
                    rmd = DoviMdReg3()
                    self.assertEqual(self.rlib.dovi_rs_pack_md_core3(rdm_bytes, rlen, ctypes.byref(rmd)), 0)
                    self.assertEqual(rmd.raw_metadata[16], 0x00010102, f"{tag}: CORE3_MD_REG3_016")
                    if rpu_tag == "no-rpu":
                        self.assertEqual(rlen, 82, f"{tag}: single-L1 CMv2.9 dm_bytes_len")
                        self.assertEqual(rdm_bytes[70], 1, f"{tag}: single-L1 CMv2.9 num_ext_blocks")
                        self.assertEqual(rmd.size, 22, f"{tag}: single-L1 CMv2.9 md_reg3.size")
                    self.assertEqual(bytes(rmd), bytes(cout.md_reg3), f"{tag}: md_reg3")

        # 2. Differential parity on dovi_build_output_dm + dm_to_bytes + pack_md_core3
        #    across NULL input, L254-present, 64-block full, and 200 randomized DM structs
        c_out_dm = DoviDmData()
        r_out_dm = DoviDmData()
        self.clib.dovi_build_output_dm(None, ctypes.byref(c_out_dm))
        self.assertEqual(self.rlib.dovi_rs_build_output_dm(None, ctypes.byref(r_out_dm)), 0)
        self.assertEqual(r_out_dm.num_ext_blocks, 1)
        self.assertEqual(r_out_dm.ext_blocks[0].level, 1)
        self._assert_dm_equal(r_out_dm, c_out_dm, "output_dm(NULL)")

        rng = random.Random(2026121102)
        for trial in range(200):
            in_dm = DoviDmData()
            in_dm.affected_dm_metadata_id = rng.randint(0, 15)
            in_dm.current_dm_metadata_id = rng.randint(0, 15)
            in_dm.scene_refresh_flag = rng.randint(0, 1)
            in_dm.signal_eotf = rng.choice([0, 65535])
            in_dm.signal_bit_depth = rng.choice([8, 10, 12])
            in_dm.signal_color_space = rng.choice([0, 1, 2])
            in_dm.signal_chroma_format = rng.choice([0, 1, 2])
            in_dm.signal_full_range_flag = rng.choice([0, 1, 2])
            in_dm.source_min_pq = rng.randint(0, 200)
            in_dm.source_max_pq = rng.randint(2000, 4095)
            in_dm.source_diagonal = rng.randint(20, 100)

            if trial == 0:
                nblk = 64  # boundary: full ext_blocks without L1
            elif trial == 1:
                nblk = 1  # existing native L254 preserved (no L1 -> synthesize leading L1)
            elif trial == 2:
                nblk = 64  # test clamping when num_ext_blocks > 64 (with L1 at idx 63)
            elif trial == 3:
                nblk = 3  # existing L1 at index 2 -> rotated to index 0
            elif trial == 4:
                nblk = 63  # room for leading L1 (fills all 64 blocks)
            else:
                nblk = rng.randint(0, 8)
            in_dm.num_ext_blocks = 100 if trial == 2 else nblk
            for bi in range(nblk):
                blk = in_dm.ext_blocks[bi]
                if trial == 1 and bi == 0:
                    blk.level = 254
                    blk.length = 2
                    blk.payload[0] = 0x01
                    blk.payload[1] = 0x04
                elif trial == 2 and bi == 63:
                    blk.level = 1
                    blk.length = 6
                    blk.payload[2] = 0x0c
                    blk.payload[3] = 0x07
                elif trial == 3 and bi == 2:
                    blk.level = 1
                    blk.length = 6
                    blk.payload[0] = 0x00
                    blk.payload[1] = 0x10
                    blk.payload[2] = 0x0b
                    blk.payload[3] = 0x80
                    blk.payload[4] = 0x05
                    blk.payload[5] = 0xc0
                elif trial in (0, 2, 3, 4):
                    blk.level = 6
                    blk.length = 2
                    blk.payload[0] = bi & 0xFF
                    blk.payload[1] = (bi * 3) & 0xFF
                else:
                    blk.level = rng.choice([1, 2, 3, 5, 6, 8, 9, 11, 254, 255])
                    blk.length = rng.randint(1, 16)
                    for j in range(blk.length):
                        blk.payload[j] = rng.getrandbits(8)

            self.clib.dovi_build_output_dm(ctypes.byref(in_dm), ctypes.byref(c_out_dm))
            self.assertEqual(
                self.rlib.dovi_rs_build_output_dm(ctypes.byref(in_dm), ctypes.byref(r_out_dm)), 0
            )
            if trial == 1:
                self.assertEqual(r_out_dm.num_ext_blocks, 2)
                self.assertEqual(r_out_dm.ext_blocks[0].level, 1)
                self.assertEqual(r_out_dm.ext_blocks[1].level, 254)
            self._assert_dm_equal(r_out_dm, c_out_dm, f"output_dm trial={trial}")

            c_bytes = (ctypes.c_uint8 * 509)()
            r_bytes = (ctypes.c_uint8 * 509)()
            clen = self.clib.dovi_rpu_to_dm_bytes(ctypes.byref(c_out_dm), c_bytes, 509)
            rlen = self.rlib.dovi_rs_dm_to_bytes(ctypes.byref(r_out_dm), r_bytes, 509)
            self.assertEqual(rlen, clen, f"dm_to_bytes len mismatch at trial={trial}")
            if clen > 0:
                self.assertEqual(bytes(r_bytes[:rlen]), bytes(c_bytes[:clen]))
                c_md = DoviMdReg3()
                r_md = DoviMdReg3()
                rc_c = self.clib.dovi_pack_md_core3(c_bytes, clen, ctypes.byref(c_md))
                rc_r = self.rlib.dovi_rs_pack_md_core3(r_bytes, rlen, ctypes.byref(r_md))
                self.assertEqual(rc_r, rc_c)
                self.assertEqual(bytes(r_md), bytes(c_md))

    def test_composer_and_inactive_el_parity(self) -> None:
        # 1. Direct C vs Rust parity on dovi_rpu_to_comp_cfg + dovi_pack_composer_regs
        #    covering real Profile 7 FEL RPU + 8->10-bit BL/EL negative-slope promotion + 50 random configs
        rpus: list[tuple[str, DoviRpuParsed]] = []
        fel_path = _resolve_fel_vector()
        if fel_path.exists():
            raw = fel_path.read_bytes()
            fbuf = (ctypes.c_uint8 * len(raw))(*raw)
            fel = DoviRpuParsed()
            self.assertEqual(self.clib.dovi_rpu_parse(None, fbuf, len(raw), 3, ctypes.byref(fel)), 0)
            rpus.append(("profile7-fel", fel))

        # 8-bit BL + 8-bit EL with negative slope
        r8 = DoviRpuParsed()
        r8.has_mapping = True
        r8.header.vdr_bit_depth_minus8 = 4
        r8.header.bl_bit_depth_minus8 = 0
        r8.header.el_bit_depth_minus8 = 0
        r8.header.coefficient_log2_denom = 14
        r8.header.disable_residual_flag = False
        for c in range(3):
            r8.mapping.num_pivots[c] = 2
            r8.mapping.pred_pivot_value[c][0] = 0
            r8.mapping.pred_pivot_value[c][1] = 255
            r8.mapping.poly_order[c][0] = 1
            r8.mapping.poly_coef_int[c][0][1] = 1
            r8.mapping.nlq_offset[c] = 128
            r8.mapping.linear_deadzone_slope_int[c] = -1
            r8.mapping.linear_deadzone_slope[c] = 4096
            r8.mapping.vdr_in_max[c] = 4194304
            r8.mapping.linear_deadzone_threshold[c] = 2048
        rpus.append(("8bit-neg-el", r8))

        rng = random.Random(2026121103)
        for idx in range(50):
            rr = DoviRpuParsed()
            rr.has_mapping = True
            rr.header.vdr_bit_depth_minus8 = rng.choice([2, 4])
            rr.header.bl_bit_depth_minus8 = rng.choice([0, 2])
            rr.header.el_bit_depth_minus8 = rng.choice([0, 2])
            rr.header.coefficient_log2_denom = rng.randint(0, 20)
            rr.header.disable_residual_flag = bool(rng.getrandbits(1))
            for c in range(3):
                rr.mapping.mapping_idc[c] = 0 if c == 0 else rng.choice([0, 1])
                np = rng.randint(2, 9 if c == 0 else 5)
                rr.mapping.num_pivots[c] = np
                for p in range(np):
                    rr.mapping.pred_pivot_value[c][p] = rng.randint(0, 255 if rr.header.bl_bit_depth_minus8 == 0 else 1023)
                for pi in range(min(np - 1, 8 if c == 0 else 4)):
                    rr.mapping.poly_order[c][pi] = rng.randint(0, 2)
                    for k in range(3):
                        rr.mapping.poly_coef_int[c][pi][k] = rng.randint(-16, 16)
                        rr.mapping.poly_coef[c][pi][k] = rng.randint(0, (1 << rr.header.coefficient_log2_denom) - 1) if rr.header.coefficient_log2_denom else 0
                if c > 0 and rr.mapping.mapping_idc[c] == 1:
                    rr.mapping.mmr_order[c - 1] = rng.randint(1, 3)
                    for k in range(22):
                        rr.mapping.mmr_coef_int[c - 1][k] = rng.randint(-8, 8)
                        rr.mapping.mmr_coef[c - 1][k] = rng.randint(0, 16383)
                rr.mapping.nlq_offset[c] = rng.randint(0, 255 if rr.header.el_bit_depth_minus8 == 0 else 1023)
                rr.mapping.linear_deadzone_slope_int[c] = rng.randint(-4, 4)
                rr.mapping.linear_deadzone_slope[c] = rng.randint(0, 16383)
                rr.mapping.vdr_in_max[c] = rng.randint(0, 4194304)
                rr.mapping.linear_deadzone_threshold[c] = rng.randint(0, 4096)
            rpus.append((f"rand-{idx}", rr))

        for label, rpu_obj in rpus:
            c_cfg = DoviCompCfg()
            r_cfg = DoviCompCfg()
            rc_c = self.clib.dovi_rpu_to_comp_cfg(ctypes.byref(rpu_obj), ctypes.byref(c_cfg))
            rc_r = self.rlib.dovi_rs_rpu_to_comp_cfg(ctypes.byref(rpu_obj), ctypes.byref(r_cfg))
            self.assertEqual(rc_r, rc_c, f"{label}: rpu_to_comp_cfg rc")
            self.assertEqual(bytes(r_cfg), bytes(c_cfg), f"{label}: comp_cfg bytes")

            c_reg = DoviComposerReg()
            r_reg = DoviComposerReg()
            rc_c = self.clib.dovi_pack_composer_regs(ctypes.byref(c_cfg), 3840, 2160, ctypes.byref(c_reg))
            rc_r = self.rlib.dovi_rs_pack_composer_regs(ctypes.byref(r_cfg), 3840, 2160, ctypes.byref(r_reg))
            self.assertEqual(rc_r, rc_c, f"{label}: pack_composer_regs rc")
            self.assertEqual(bytes(r_reg), bytes(c_reg), f"{label}: comp_reg bytes")

        # 2. Inactive EL (el_enabled=False) vs Active EL (el_enabled=True) parity against C dovi_control_path
        if self.has_c_output_dm:
            for label, rpu_obj in rpus[:2]:
                for el_en in (False, True):
                    cin = DoviCtrlInput(
                        src_format=0,
                        dst_format=0,
                        video_width=3840,
                        video_height=2160,
                        vout_width=3840,
                        vout_height=2160,
                        use_ll_flag=False,
                        ll_rgb_desired=False,
                        el_enabled=el_en,
                        el_halfsize=el_en,
                        dovi2hdr10_nomapping=False,
                        rpu=ctypes.pointer(rpu_obj),
                        hdr10_in=None,
                        vsvdb=None,
                        vsvdb_len=0,
                        osd_width=1920,
                        osd_height=1080,
                    )
                    cout = DoviCtrlOutputWithDiag()
                    self.assertEqual(self.clib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)

                    r_reg = DoviComposerReg()
                    r_el_active = ctypes.c_bool(False)
                    self.assertEqual(
                        self.rlib.dovi_rs_synthesize_composer(
                            ctypes.byref(rpu_obj), 3840, 2160, el_en,
                            ctypes.byref(r_reg), ctypes.byref(r_el_active),
                        ),
                        0,
                    )
                    self.assertEqual(r_el_active.value, cout.el_active, f"{label}/el={el_en}: el_active")
                    self.assertEqual(bytes(r_reg), bytes(cout.comp_reg), f"{label}/el={el_en}: comp_reg")
                    if not el_en:
                        self.assertFalse(r_el_active.value)
                        self.assertEqual(r_reg.el_nlq_offset_y, 0)
                        self.assertEqual(r_reg.el_nlq_offset_u, 0)
                        self.assertEqual(r_reg.el_nlq_off_v, 0)
                        self.assertEqual(list(r_reg.el_coefficient_y), [0, 0, 0])
                        self.assertEqual(list(r_reg.el_coefficient_u), [0, 0, 0])
                        self.assertEqual(list(r_reg.el_coefficient_v), [0, 0, 0])

    @staticmethod
    def _build_t35_payload(
        *,
        num_windows: int = 1,
        raw_target_lum: int = 4_000_000,
        maxscl: tuple[int, int, int] = (38000, 40000, 32000),
        avg_maxrgb: int = 2500,
        dist: list[tuple[int, int]] | None = None,
        tone_mapping: bool = True,
        knee_x: int = 2048,
        knee_y: int = 2834,
        anchors: list[int] | None = None,
        color_sat: bool = False,
        color_sat_weight: int = 8,
    ) -> bytes:
        if dist is None:
            dist = [
                (1, 1), (5, 10), (10, 30), (25, 120), (50, 350),
                (75, 800), (90, 2000), (95, 6000), (98, 18000), (99, 40000),
            ]
        if anchors is None:
            anchors = [230, 444, 617, 747, 838, 900, 942, 974, 1000] if tone_mapping else []

        bits: list[int] = []

        def push_u(n: int, v: int) -> None:
            for i in range(n - 1, -1, -1):
                bits.append((v >> i) & 1)

        push_u(2, num_windows)
        for _ in range(1, num_windows):
            # ST 2094-40 Table 1: 153 bits per secondary window geometry
            for _ in range(4):
                push_u(16, 120)
            for _ in range(2):
                push_u(16, 60)
            push_u(8, 0)
            for _ in range(3):
                push_u(16, 30)
            push_u(1, 0)

        push_u(27, raw_target_lum)
        push_u(1, 0)  # targeted_system_display_actual_peak_luminance_flag

        for w in range(num_windows):
            for c in range(3):
                push_u(17, maxscl[c] if w == 0 else maxscl[c] // 2)
            push_u(17, avg_maxrgb if w == 0 else avg_maxrgb // 2)
            push_u(4, len(dist))
            for pct, val in dist:
                push_u(7, pct)
                push_u(17, val if w == 0 else val // 2)
            push_u(10, 25)  # fraction_bright_pixels

        push_u(1, 0)  # mastering_display_actual_peak_luminance_flag

        for w in range(num_windows):
            tm = tone_mapping if w == 0 else False
            push_u(1, 1 if tm else 0)
            if tm:
                push_u(12, knee_x)
                push_u(12, knee_y)
                push_u(4, len(anchors))
                for a in anchors:
                    push_u(10, a)
            cs = color_sat if w == 0 else False
            push_u(1, 1 if cs else 0)
            if cs:
                push_u(6, color_sat_weight)

        out = bytearray([0xB5, 0x00, 0x3C, 0x00, 0x01, 0x04, 0x01])
        for byte_idx in range((len(bits) + 7) // 8):
            b = 0
            for bit in range(8):
                idx = byte_idx * 8 + bit
                if idx < len(bits) and bits[idx]:
                    b |= 1 << (7 - bit)
            out.append(b)
        return bytes(out)

    def _assert_hdr10plus_md_equal(
        self, r_md: DoviHdr10PlusMd, c_md: DoviHdr10PlusMd, label: str
    ) -> None:
        self.assertEqual(r_md.target_display_max_lum_0001, c_md.target_display_max_lum_0001, label)
        self.assertEqual(list(r_md.maxscl_01), list(c_md.maxscl_01), label)
        self.assertEqual(r_md.avg_maxrgb_01, c_md.avg_maxrgb_01, label)
        self.assertEqual(r_md.num_dist, c_md.num_dist, label)
        self.assertEqual(list(r_md.dist_pct), list(c_md.dist_pct), label)
        self.assertEqual(list(r_md.dist_val_01), list(c_md.dist_val_01), label)
        self.assertEqual(r_md.tone_mapping_flag, c_md.tone_mapping_flag, label)
        self.assertEqual(r_md.knee_x_12, c_md.knee_x_12, label)
        self.assertEqual(r_md.knee_y_12, c_md.knee_y_12, label)
        self.assertEqual(r_md.num_anchors, c_md.num_anchors, label)
        self.assertEqual(list(r_md.anchors_10), list(c_md.anchors_10), label)
        self.assertEqual(r_md.color_sat_flag, c_md.color_sat_flag, label)
        self.assertEqual(r_md.color_sat_weight, c_md.color_sat_weight, label)
        self.assertEqual(r_md.has_mdcv, c_md.has_mdcv, label)
        self.assertEqual(r_md.has_cll, c_md.has_cll, label)
        self.assertEqual(r_md.source_min_pq, c_md.source_min_pq, label)
        self.assertEqual(r_md.source_max_pq, c_md.source_max_pq, label)
        self.assertEqual(r_md.max_cll, c_md.max_cll, label)
        self.assertEqual(r_md.max_fall, c_md.max_fall, label)
        self.assertEqual(r_md.min_lum_10000, c_md.min_lum_10000, label)
        self.assertEqual(r_md.max_lum, c_md.max_lum, label)

    def _assert_hdr10plus_ctx_equal(
        self, r_ctx: DoviHdr10PlusCtx, c_ctx: DoviHdr10PlusCtx, label: str
    ) -> None:
        self.assertEqual(r_ctx.valid, c_ctx.valid, label)
        self.assertEqual(r_ctx.prev_min_pq, c_ctx.prev_min_pq, label)
        self.assertEqual(r_ctx.prev_max_pq, c_ctx.prev_max_pq, label)
        self.assertEqual(r_ctx.prev_avg_pq, c_ctx.prev_avg_pq, label)
        self.assertEqual(r_ctx.ema_avg_pq, c_ctx.ema_avg_pq, label)
        self.assertEqual(r_ctx.ema_max_pq, c_ctx.ema_max_pq, label)
        self.assertEqual(r_ctx.prev_num_anchors, c_ctx.prev_num_anchors, label)
        self.assertEqual(list(r_ctx.prev_anchors_10), list(c_ctx.prev_anchors_10), label)

    def test_hdr10plus_c_differential_parity(self) -> None:
        if not self.has_c_hdr10plus:
            self.skipTest("dovi_hdr10plus not present in this libdovi_clean build")

        # 1. Targeted ST 2094-40 T.35 scenarios: single-window, 2-window, 3-window,
        #    0-anchor deg=1 knee, 1-nit target scaling (400 & 1000), 0 fallback,
        #    color saturation, and MDCV SEI 137 PQ derivation
        scenarios = [
            ("single-win-4000nit-9anc", self._build_t35_payload(num_windows=1, raw_target_lum=4_000_000, color_sat=True, color_sat_weight=10), None),
            ("two-win-153b-skip", self._build_t35_payload(num_windows=2, raw_target_lum=4_000_000), None),
            ("three-win-153b-skip", self._build_t35_payload(num_windows=3, raw_target_lum=10_000_000), None),
            ("zero-anchor-deg1-knee", self._build_t35_payload(num_windows=1, raw_target_lum=4_000_000, tone_mapping=True, knee_x=1638, knee_y=2457, anchors=[]), None),
            ("one-nit-target-400", self._build_t35_payload(num_windows=1, raw_target_lum=400), None),
            ("one-nit-target-1000", self._build_t35_payload(num_windows=1, raw_target_lum=1000), None),
            ("target-zero-fallback", self._build_t35_payload(num_windows=1, raw_target_lum=0, tone_mapping=False), None),
            (
                "mdcv-sei137-derivation",
                self._build_t35_payload(num_windows=1, raw_target_lum=400),
                {"has_mdcv": True, "has_cll": True, "source_min_pq": 0, "source_max_pq": 0, "min_lum_10000": 50, "max_lum": 4000, "max_cll": 3980, "max_fall": 250},
            ),
            (
                "cll-only-l6",
                self._build_t35_payload(num_windows=1, raw_target_lum=4_000_000),
                {"has_mdcv": False, "has_cll": True, "max_cll": 1200, "max_fall": 180},
            ),
            (
                "mdcv-precomputed-pq",
                self._build_t35_payload(num_windows=1, raw_target_lum=4_000_000),
                {"has_mdcv": True, "has_cll": False, "source_min_pq": 7, "source_max_pq": 3696, "min_lum_10000": 1, "max_lum": 4000},
            ),
        ]

        for label, t35_bytes, mdcv in scenarios:
            t35_arr = (ctypes.c_uint8 * len(t35_bytes))(*t35_bytes)
            c_md = DoviHdr10PlusMd()
            r_md = DoviHdr10PlusMd()
            rc_c = self.clib.dovi_hdr10plus_parse_t35(t35_arr, len(t35_bytes), ctypes.byref(c_md))
            rc_r = self.rlib.dovi_rs_hdr10plus_parse_t35(t35_arr, len(t35_bytes), ctypes.byref(r_md))
            self.assertEqual(rc_r, rc_c, f"{label}: parse_t35 rc")
            self.assertEqual(rc_c, 0, f"{label}: parse_t35 failed")
            self._assert_hdr10plus_md_equal(r_md, c_md, f"{label}: parse_t35 md")

            if mdcv is not None:
                for k, v in mdcv.items():
                    setattr(c_md, k, v)
                    setattr(r_md, k, v)

            # Pack & parse 27-byte VSIF byte-for-byte parity
            c_vsif = (ctypes.c_uint8 * 27)()
            r_vsif = (ctypes.c_uint8 * 27)()
            self.assertEqual(self.clib.dovi_hdr10plus_pack_vsif27(ctypes.byref(c_md), c_vsif), 0)
            self.assertEqual(self.rlib.dovi_rs_hdr10plus_pack_vsif27(ctypes.byref(r_md), r_vsif), 0)
            self.assertEqual(bytes(r_vsif), bytes(c_vsif), f"{label}: pack_vsif27 bytes")

            c_vmd = DoviHdr10PlusMd()
            r_vmd = DoviHdr10PlusMd()
            rc_vc = self.clib.dovi_hdr10plus_parse_vsif27(c_vsif, ctypes.byref(c_vmd))
            rc_vr = self.rlib.dovi_rs_hdr10plus_parse_vsif27(r_vsif, ctypes.byref(r_vmd))
            self.assertEqual(rc_vr, rc_vc, f"{label}: parse_vsif27 rc")
            self.assertEqual(rc_vc, 0, f"{label}: parse_vsif27 failed")
            self._assert_hdr10plus_md_equal(r_vmd, c_vmd, f"{label}: parse_vsif27 md")

            # Synthesize CMv2.9 P8.1 RPU from both T.35 md and VSIF27 md
            for subtag, cm, rm in [("t35", c_md, r_md), ("vsif27", c_vmd, r_vmd)]:
                c_ctx = DoviHdr10PlusCtx()
                r_ctx = DoviHdr10PlusCtx()
                self.clib.dovi_hdr10plus_ctx_init(ctypes.byref(c_ctx))
                self.rlib.dovi_rs_hdr10plus_ctx_init(ctypes.byref(r_ctx))

                c_rpu = (ctypes.c_uint8 * 384)()
                r_rpu = (ctypes.c_uint8 * 384)()
                clen = self.clib.dovi_hdr10plus_to_rpu(ctypes.byref(c_ctx), ctypes.byref(cm), c_rpu, 384)
                rlen = self.rlib.dovi_rs_hdr10plus_to_rpu(ctypes.byref(r_ctx), ctypes.byref(rm), r_rpu, 384)
                self.assertEqual(rlen, clen, f"{label}/{subtag}: to_rpu len")
                self.assertGreater(clen, 32, f"{label}/{subtag}: to_rpu failed")
                self.assertEqual(bytes(r_rpu[:rlen]), bytes(c_rpu[:clen]), f"{label}/{subtag}: to_rpu bytes")
                self._assert_hdr10plus_ctx_equal(r_ctx, c_ctx, f"{label}/{subtag}: ctx")

                # Verify synthesized RPU parses cleanly under strict CRC-32 with NO unsolicited L254
                parsed = DoviRpuParsed()
                self.assertEqual(self.clib.dovi_rpu_parse(None, r_rpu, rlen, 3, ctypes.byref(parsed)), 0, f"{label}/{subtag}: strict parse")
                self.assertTrue(parsed.crc32_valid)
                for bi in range(parsed.dm.num_ext_blocks):
                    self.assertNotEqual(parsed.dm.ext_blocks[bi].level, 254, f"{label}/{subtag}: unsolicited L254")
                if label == "mdcv-sei137-derivation" and subtag == "t35":
                    self.assertEqual(parsed.dm.source_min_pq, 62)
                    self.assertLessEqual(abs(parsed.dm.source_max_pq - 3696), 2)
                    self.assertEqual(parsed.dm.num_ext_blocks, 4)
                    self.assertEqual(parsed.dm.ext_blocks[3].level, 6)

        # 2. Multi-frame stateful shot-hysteresis + intra-shot EMA parity
        c_ctx = DoviHdr10PlusCtx()
        r_ctx = DoviHdr10PlusCtx()
        self.clib.dovi_hdr10plus_ctx_init(ctypes.byref(c_ctx))
        self.rlib.dovi_rs_hdr10plus_ctx_init(ctypes.byref(r_ctx))

        seq_t35 = [
            self._build_t35_payload(avg_maxrgb=2500, dist=[(1, 1), (50, 350), (99, 40000)]),
            self._build_t35_payload(avg_maxrgb=2600, dist=[(1, 1), (50, 420), (99, 39500)]),
            self._build_t35_payload(avg_maxrgb=2550, dist=[(1, 1), (50, 380), (99, 40500)]),
            self._build_t35_payload(avg_maxrgb=50, maxscl=(200, 200, 200), dist=[(1, 0), (50, 20), (99, 200)]),
            self._build_t35_payload(avg_maxrgb=50, maxscl=(200, 200, 200), dist=[(1, 0), (50, 20), (99, 200)], anchors=[150, 300, 500, 700, 850]),
        ]
        for fi, payload in enumerate(seq_t35):
            arr = (ctypes.c_uint8 * len(payload))(*payload)
            cm = DoviHdr10PlusMd()
            rm = DoviHdr10PlusMd()
            self.assertEqual(self.clib.dovi_hdr10plus_parse_t35(arr, len(payload), ctypes.byref(cm)), 0)
            self.assertEqual(self.rlib.dovi_rs_hdr10plus_parse_t35(arr, len(payload), ctypes.byref(rm)), 0)
            c_rpu = (ctypes.c_uint8 * 384)()
            r_rpu = (ctypes.c_uint8 * 384)()
            clen = self.clib.dovi_hdr10plus_to_rpu(ctypes.byref(c_ctx), ctypes.byref(cm), c_rpu, 384)
            rlen = self.rlib.dovi_rs_hdr10plus_to_rpu(ctypes.byref(r_ctx), ctypes.byref(rm), r_rpu, 384)
            self.assertEqual(rlen, clen, f"seq frame {fi}: len")
            self.assertEqual(bytes(r_rpu[:rlen]), bytes(c_rpu[:clen]), f"seq frame {fi}: rpu bytes")
            self._assert_hdr10plus_ctx_equal(r_ctx, c_ctx, f"seq frame {fi}: ctx")

        # 3. 100 randomized DoviHdr10PlusMd fuzz structs (stateless & stateful) + negative cases
        rng = random.Random(2026121199)
        self.clib.dovi_hdr10plus_ctx_init(ctypes.byref(c_ctx))
        self.rlib.dovi_rs_hdr10plus_ctx_init(ctypes.byref(r_ctx))
        for trial in range(100):
            md = DoviHdr10PlusMd()
            md.target_display_max_lum_0001 = rng.choice([0, 1_000_000, 4_000_000, 6_000_000, 10_000_000, 40_000_000])
            for c in range(3):
                md.maxscl_01[c] = rng.randint(0, 100_000)
            md.avg_maxrgb_01 = rng.randint(0, 50_000)
            nd = rng.randint(0, 15)
            md.num_dist = nd
            pcts = sorted(rng.sample(range(1, 101), nd)) if nd > 0 else []
            for i, p in enumerate(pcts):
                md.dist_pct[i] = p
                md.dist_val_01[i] = rng.randint(0, 100_000)
            md.tone_mapping_flag = bool(rng.getrandbits(1))
            md.knee_x_12 = rng.randint(0, 4095)
            md.knee_y_12 = rng.randint(0, 4095)
            na = rng.randint(0, 15) if md.tone_mapping_flag else 0
            md.num_anchors = na
            for i in range(na):
                md.anchors_10[i] = rng.randint(0, 1023)
            md.color_sat_flag = bool(rng.getrandbits(1))
            md.color_sat_weight = rng.randint(0, 63)
            md.has_mdcv = bool(rng.getrandbits(1))
            md.has_cll = bool(rng.getrandbits(1))
            md.source_min_pq = rng.choice([0, 7, 62])
            md.source_max_pq = rng.choice([0, 3079, 3696])
            md.max_cll = rng.randint(0, 10_000)
            md.max_fall = rng.randint(0, 4_000)
            md.min_lum_10000 = rng.choice([0, 1, 50, 100])
            md.max_lum = rng.choice([0, 1000, 4000, 10_000])

            c_vsif = (ctypes.c_uint8 * 27)()
            r_vsif = (ctypes.c_uint8 * 27)()
            self.assertEqual(self.clib.dovi_hdr10plus_pack_vsif27(ctypes.byref(md), c_vsif), 0)
            self.assertEqual(self.rlib.dovi_rs_hdr10plus_pack_vsif27(ctypes.byref(md), r_vsif), 0)
            self.assertEqual(bytes(r_vsif), bytes(c_vsif), f"rand {trial}: pack_vsif27")

            use_ctx = (trial % 2) == 0
            c_rpu = (ctypes.c_uint8 * 384)()
            r_rpu = (ctypes.c_uint8 * 384)()
            clen = self.clib.dovi_hdr10plus_to_rpu(
                ctypes.byref(c_ctx) if use_ctx else None, ctypes.byref(md), c_rpu, 384
            )
            rlen = self.rlib.dovi_rs_hdr10plus_to_rpu(
                ctypes.byref(r_ctx) if use_ctx else None, ctypes.byref(md), r_rpu, 384
            )
            self.assertEqual(rlen, clen, f"rand {trial}: to_rpu len")
            self.assertGreater(clen, 32, f"rand {trial}: to_rpu rc")
            self.assertEqual(bytes(r_rpu[:rlen]), bytes(c_rpu[:clen]), f"rand {trial}: to_rpu bytes")
            if use_ctx:
                self._assert_hdr10plus_ctx_equal(r_ctx, c_ctx, f"rand {trial}: ctx")

        # Negative parse parity (bad framing, truncated, bad VSIF OUI/app_ver)
        for bad in [b"\x00" * 20, b"\xB5\x00\x3C\x00\x01\x04\x02" + b"\x00" * 16, b"\xB5\x00\x3C\x00\x01\x04\x01"]:
            arr = (ctypes.c_uint8 * len(bad))(*bad)
            cm = DoviHdr10PlusMd()
            rm = DoviHdr10PlusMd()
            self.assertEqual(
                self.rlib.dovi_rs_hdr10plus_parse_t35(arr, len(bad), ctypes.byref(rm)),
                self.clib.dovi_hdr10plus_parse_t35(arr, len(bad), ctypes.byref(cm)),
            )
        for bad_v in [b"\x00" * 27, b"\x8B\x84\x90\x00" + b"\x00" * 23]:
            arr = (ctypes.c_uint8 * 27)(*bad_v)
            cm = DoviHdr10PlusMd()
            rm = DoviHdr10PlusMd()
            self.assertEqual(
                self.rlib.dovi_rs_hdr10plus_parse_vsif27(arr, ctypes.byref(rm)),
                self.clib.dovi_hdr10plus_parse_vsif27(arr, ctypes.byref(cm)),
            )


if __name__ == "__main__":
    unittest.main()
