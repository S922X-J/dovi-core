import ctypes
import json
import platform
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO_ROOT / "build"
SHLIB_PATH = BUILD_DIR / (
    "libdovi_clean.dylib" if platform.system() == "Darwin" else "libdovi_clean.so"
)

FEL_VECTOR_PATH = (
    REPO_ROOT
    / "artifacts/dovi-ko-reverse-eng-fmw/oracle/derivatives/resume-20261014/first-candidate.bin"
)
FEL_OBSERVED_PATH = (
    REPO_ROOT / "artifacts/dovi-ko-reverse-eng-3qp/oracle/derivatives/observed.json"
)


class DoviRpuHeader(ctypes.Structure):
    _fields_ = [
        ("rpu_nal_prefix", ctypes.c_uint8),
        ("rpu_type", ctypes.c_uint8),
        ("rpu_format", ctypes.c_uint16),
        ("vdr_rpu_profile", ctypes.c_uint8),
        ("vdr_rpu_level", ctypes.c_uint8),
        ("vdr_seq_info_present_flag", ctypes.c_bool),
        ("chroma_resampling_explicit_filter_flag", ctypes.c_bool),
        ("coefficient_data_type", ctypes.c_uint8),
        ("coefficient_log2_denom", ctypes.c_uint32),
        ("vdr_rpu_normalized_idc", ctypes.c_uint8),
        ("bl_video_full_range_flag", ctypes.c_bool),
        ("bl_bit_depth_minus8", ctypes.c_uint8),
        ("el_bit_depth_minus8", ctypes.c_uint8),
        ("vdr_bit_depth_minus8", ctypes.c_uint8),
        ("spatial_resampling_filter_flag", ctypes.c_bool),
        ("reserved_zero_3bits", ctypes.c_uint8),
        ("el_spatial_resampling_filter_flag", ctypes.c_bool),
        ("disable_residual_flag", ctypes.c_bool),
        ("vdr_dm_metadata_present_flag", ctypes.c_bool),
        ("use_prev_vdr_rpu_flag", ctypes.c_bool),
        ("prev_vdr_rpu_id", ctypes.c_uint32),
    ]


class DoviRpuMapping(ctypes.Structure):
    _fields_ = [
        ("vdr_rpu_id", ctypes.c_uint32),
        ("mapping_color_space", ctypes.c_uint32),
        ("mapping_chroma_format_idc", ctypes.c_uint32),
        ("num_pivots", ctypes.c_uint32 * 3),
        ("pred_pivot_value", (ctypes.c_uint32 * 9) * 3),
        ("mapping_idc", ctypes.c_uint32 * 3),
        ("poly_order", (ctypes.c_uint32 * 8) * 3),
        ("poly_coef_int", ((ctypes.c_int32 * 3) * 8) * 3),
        ("poly_coef", ((ctypes.c_uint32 * 3) * 8) * 3),
        ("mmr_order", ctypes.c_uint32 * 2),
        ("mmr_coef_int", (ctypes.c_int32 * 22) * 2),
        ("mmr_coef", (ctypes.c_uint32 * 22) * 2),
        ("nlq_method_idc", ctypes.c_uint32),
        ("nlq_num_pivots", ctypes.c_uint32),
        ("nlq_pred_pivot_value", ctypes.c_uint32 * 2),
        ("nlq_offset", ctypes.c_uint32 * 3),
        ("vdr_in_max_int", ctypes.c_int32 * 3),
        ("vdr_in_max", ctypes.c_uint32 * 3),
        ("linear_deadzone_slope_int", ctypes.c_int32 * 3),
        ("linear_deadzone_slope", ctypes.c_uint32 * 3),
        ("linear_deadzone_threshold_int", ctypes.c_int32 * 3),
        ("linear_deadzone_threshold", ctypes.c_uint32 * 3),
    ]


class DoviDmExtBlock(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint32),
        ("level", ctypes.c_uint8),
        ("payload", ctypes.c_uint8 * 64),
    ]


class DoviDmData(ctypes.Structure):
    _fields_ = [
        ("affected_dm_metadata_id", ctypes.c_uint32),
        ("current_dm_metadata_id", ctypes.c_uint32),
        ("scene_refresh_flag", ctypes.c_uint32),
        ("ycc_to_rgb_coef", ctypes.c_int16 * 9),
        ("ycc_to_rgb_offset", ctypes.c_uint32 * 3),
        ("rgb_to_lms_coef", ctypes.c_int16 * 9),
        ("signal_eotf", ctypes.c_uint16),
        ("signal_eotf_param0", ctypes.c_uint16),
        ("signal_eotf_param1", ctypes.c_uint16),
        ("signal_eotf_param2", ctypes.c_uint32),
        ("signal_bit_depth", ctypes.c_uint8),
        ("signal_color_space", ctypes.c_uint8),
        ("signal_chroma_format", ctypes.c_uint8),
        ("signal_full_range_flag", ctypes.c_uint8),
        ("source_min_pq", ctypes.c_uint16),
        ("source_max_pq", ctypes.c_uint16),
        ("source_diagonal", ctypes.c_uint16),
        ("num_ext_blocks", ctypes.c_uint32),
        ("ext_blocks", DoviDmExtBlock * 64),
    ]


class DoviRpuParsed(ctypes.Structure):
    _fields_ = [
        ("header", DoviRpuHeader),
        ("mapping", DoviRpuMapping),
        ("dm", DoviDmData),
        ("has_mapping", ctypes.c_bool),
        ("has_dm", ctypes.c_bool),
        ("mel_detected", ctypes.c_bool),
        ("crc32_stored", ctypes.c_uint32),
        ("crc32_computed", ctypes.c_uint32),
        ("crc32_valid", ctypes.c_bool),
    ]


class DoviCompCfg(ctypes.Structure):
    _fields_ = [
        ("rpu_vdr_bit_depth", ctypes.c_uint32),
        ("rpu_bl_bit_depth", ctypes.c_uint32),
        ("rpu_el_bit_depth", ctypes.c_uint32),
        ("coefficient_log2_denom", ctypes.c_uint32),
        ("num_pivots", ctypes.c_uint32 * 3),
        ("pivot_value", (ctypes.c_uint32 * 9) * 3),
        ("mapping_idc", ctypes.c_uint32 * 3),
        ("poly_order", (ctypes.c_uint32 * 8) * 3),
        ("poly_coef_int", ((ctypes.c_int32 * 3) * 8) * 3),
        ("poly_coef", ((ctypes.c_uint32 * 3) * 8) * 3),
        ("mmr_order", ctypes.c_uint32 * 2),
        ("mmr_coef_int", (ctypes.c_int32 * 22) * 2),
        ("mmr_coef", (ctypes.c_uint32 * 22) * 2),
        ("nlq_method_idc", ctypes.c_uint8),
        ("disable_residual_flag", ctypes.c_uint8),
        ("el_spatial_resampling_filter_flag", ctypes.c_uint8),
        ("bl_video_full_range_flag", ctypes.c_uint8),
        ("nlq_offset", ctypes.c_uint32 * 3),
        ("nlq_coeff_int", (ctypes.c_int32 * 3) * 3),
        ("nlq_coeff", (ctypes.c_uint32 * 3) * 3),
        ("spatial_resampling_filter_flag", ctypes.c_uint32),
        ("spatial_resampling_explicit_filter_flag", ctypes.c_uint32),
        ("spatial_filter_reserved", ctypes.c_uint32),
        ("spatial_filter_mode", ctypes.c_uint32 * 8),
        ("spatial_filter_extra", ctypes.c_uint32 * 2),
        ("spatial_filter_coeff", ctypes.c_int32 * 120),
    ]


class DoviComposerReg(ctypes.Structure):
    _fields_ = [
        ("composer_mode", ctypes.c_uint32),
        ("vdr_resolution", ctypes.c_uint32),
        ("bit_depth", ctypes.c_uint32),
        ("coefficient_log2_denominator", ctypes.c_uint32),
        ("bl_num_pivots_y", ctypes.c_uint32),
        ("bl_pivot", ctypes.c_uint32 * 5),
        ("bl_order", ctypes.c_uint32),
        ("bl_coefficient_y", (ctypes.c_uint32 * 3) * 8),
        ("el_nlq_offset_y", ctypes.c_uint32),
        ("el_coefficient_y", ctypes.c_uint32 * 3),
        ("mapping_idc_u", ctypes.c_uint32),
        ("bl_num_pivots_u", ctypes.c_uint32),
        ("bl_pivot_u", ctypes.c_uint32 * 3),
        ("bl_order_u", ctypes.c_uint32),
        ("bl_coefficient_u", (ctypes.c_uint32 * 3) * 4),
        ("mmr_coefficient_u", (ctypes.c_uint32 * 2) * 22),
        ("mmr_order_u", ctypes.c_uint32),
        ("el_nlq_offset_u", ctypes.c_uint32),
        ("el_coefficient_u", ctypes.c_uint32 * 3),
        ("mapping_idc_v", ctypes.c_uint32),
        ("bl_num_pivots_v", ctypes.c_uint32),
        ("bl_pivot_v", ctypes.c_uint32 * 3),
        ("bl_order_v", ctypes.c_uint32),
        ("bl_coefficient_v", (ctypes.c_uint32 * 3) * 4),
        ("mmr_coefficient_v", (ctypes.c_uint32 * 2) * 22),
        ("mmr_order_v", ctypes.c_uint32),
        ("el_nlq_off_v", ctypes.c_uint32),
        ("el_coefficient_v", ctypes.c_uint32 * 3),
    ]


class DoviDmReg1(ctypes.Structure):
    _fields_ = [
        ("s_range", ctypes.c_uint32),
        ("s_range_inverse", ctypes.c_uint32),
        ("frame_fmt1", ctypes.c_uint32),
        ("frame_fmt2", ctypes.c_uint32),
        ("frame_pixel_def", ctypes.c_uint32),
        ("y2rgb_coeff1", ctypes.c_uint32),
        ("y2rgb_coeff2", ctypes.c_uint32),
        ("y2rgb_coeff3", ctypes.c_uint32),
        ("y2rgb_coeff4", ctypes.c_uint32),
        ("y2rgb_coeff5", ctypes.c_uint32),
        ("y2rgb_off1", ctypes.c_uint32),
        ("y2rgb_off2", ctypes.c_uint32),
        ("y2rgb_off3", ctypes.c_uint32),
        ("eotf", ctypes.c_uint32),
        ("a2b_coeff1", ctypes.c_uint32),
        ("a2b_coeff2", ctypes.c_uint32),
        ("a2b_coeff3", ctypes.c_uint32),
        ("a2b_coeff4", ctypes.c_uint32),
        ("a2b_coeff5", ctypes.c_uint32),
        ("c2d_coeff1", ctypes.c_uint32),
        ("c2d_coeff2", ctypes.c_uint32),
        ("c2d_coeff3", ctypes.c_uint32),
        ("c2d_coeff4", ctypes.c_uint32),
        ("c2d_coeff5", ctypes.c_uint32),
        ("c2d_off", ctypes.c_uint32),
        ("active_left_top", ctypes.c_uint32),
        ("active_bottom_right", ctypes.c_uint32),
    ]


class DoviDmReg2(ctypes.Structure):
    _fields_ = [
        ("s_range", ctypes.c_uint32),
        ("s_range_inverse", ctypes.c_uint32),
        ("y2rgb_coeff1", ctypes.c_uint32),
        ("y2rgb_coeff2", ctypes.c_uint32),
        ("y2rgb_coeff3", ctypes.c_uint32),
        ("y2rgb_coeff4", ctypes.c_uint32),
        ("y2rgb_coeff5", ctypes.c_uint32),
        ("y2rgb_off1", ctypes.c_uint32),
        ("y2rgb_off2", ctypes.c_uint32),
        ("y2rgb_off3", ctypes.c_uint32),
        ("frame_fmt", ctypes.c_uint32),
        ("eotf", ctypes.c_uint32),
        ("a2b_coeff1", ctypes.c_uint32),
        ("a2b_coeff2", ctypes.c_uint32),
        ("a2b_coeff3", ctypes.c_uint32),
        ("a2b_coeff4", ctypes.c_uint32),
        ("a2b_coeff5", ctypes.c_uint32),
        ("c2d_coeff1", ctypes.c_uint32),
        ("c2d_coeff2", ctypes.c_uint32),
        ("c2d_coeff3", ctypes.c_uint32),
        ("c2d_coeff4", ctypes.c_uint32),
        ("c2d_coeff5", ctypes.c_uint32),
        ("c2d_off", ctypes.c_uint32),
        ("vdr_res", ctypes.c_uint32),
    ]


class DoviDmReg3(ctypes.Structure):
    _fields_ = [
        ("d2c_coeff1", ctypes.c_uint32),
        ("d2c_coeff2", ctypes.c_uint32),
        ("d2c_coeff3", ctypes.c_uint32),
        ("d2c_coeff4", ctypes.c_uint32),
        ("d2c_coeff5", ctypes.c_uint32),
        ("b2a_coeff1", ctypes.c_uint32),
        ("b2a_coeff2", ctypes.c_uint32),
        ("b2a_coeff3", ctypes.c_uint32),
        ("b2a_coeff4", ctypes.c_uint32),
        ("b2a_coeff5", ctypes.c_uint32),
        ("eotf_param1", ctypes.c_uint32),
        ("eotf_param2", ctypes.c_uint32),
        ("ipt_scale", ctypes.c_uint32),
        ("ipt_off1", ctypes.c_uint32),
        ("ipt_off2", ctypes.c_uint32),
        ("ipt_off3", ctypes.c_uint32),
        ("output_range1", ctypes.c_uint32),
        ("output_range2", ctypes.c_uint32),
        ("rgb2yuv_coeff_reg1", ctypes.c_uint32),
        ("rgb2yuv_coeff_reg2", ctypes.c_uint32),
        ("rgb2yuv_coeff_reg3", ctypes.c_uint32),
        ("rgb2yuv_coeff_reg4", ctypes.c_uint32),
        ("rgb2yuv_coeff_reg5", ctypes.c_uint32),
        ("rgb2yuv_off0", ctypes.c_uint32),
        ("rgb2yuv_off1", ctypes.c_uint32),
        ("rgb2yuv_off2", ctypes.c_uint32),
    ]


class DoviDmLut(ctypes.Structure):
    _fields_ = [
        ("tm_lut_i", ctypes.c_uint32 * 256),
        ("tm_lut_s", ctypes.c_uint32 * 256),
        ("sm_lut_i", ctypes.c_uint32 * 256),
        ("sm_lut_s", ctypes.c_uint32 * 256),
        ("g_2_l", ctypes.c_uint32 * 256),
    ]


class DoviMdReg3(ctypes.Structure):
    _fields_ = [
        ("raw_metadata", ctypes.c_uint32 * 512),
        ("size", ctypes.c_uint32),
    ]


class DoviHdr10InfoFrame(ctypes.Structure):
    _fields_ = [(f"b{i}", ctypes.c_uint8) for i in range(29)]


class DoviVsvdbInfo(ctypes.Structure):
    _fields_ = [
        ("valid", ctypes.c_bool),
        ("version", ctypes.c_uint8),
        ("length", ctypes.c_uint8),
        ("dm_version", ctypes.c_uint8),
        ("v2_interface", ctypes.c_uint8),
        ("supports_10b_12b_444", ctypes.c_uint8),
        ("supports_2160p60", ctypes.c_bool),
        ("supports_yuv422_12bit", ctypes.c_bool),
        ("supports_global_dimming", ctypes.c_bool),
        ("supports_backlight_ctrl", ctypes.c_bool),
        ("low_latency", ctypes.c_bool),
        ("std_mode", ctypes.c_bool),
        ("t_min_pq", ctypes.c_uint16),
        ("t_max_pq", ctypes.c_uint16),
        ("rx", ctypes.c_int32),
        ("ry", ctypes.c_int32),
        ("gx", ctypes.c_int32),
        ("gy", ctypes.c_int32),
        ("bx", ctypes.c_int32),
        ("by", ctypes.c_int32),
        ("wx", ctypes.c_int32),
        ("wy", ctypes.c_int32),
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


class DoviCtrlInput(ctypes.Structure):
    _fields_ = [
        ("src_format", ctypes.c_int),
        ("dst_format", ctypes.c_int),
        ("video_width", ctypes.c_uint32),
        ("video_height", ctypes.c_uint32),
        ("vout_width", ctypes.c_uint32),
        ("vout_height", ctypes.c_uint32),
        ("use_ll_flag", ctypes.c_bool),
        ("ll_rgb_desired", ctypes.c_bool),
        ("el_enabled", ctypes.c_bool),
        ("el_halfsize", ctypes.c_bool),
        ("dovi2hdr10_nomapping", ctypes.c_bool),
        ("rpu", ctypes.POINTER(DoviRpuParsed)),
        ("hdr10_in", ctypes.c_void_p),
        ("vsvdb", ctypes.POINTER(ctypes.c_uint8)),
        ("vsvdb_len", ctypes.c_size_t),
        ("osd_width", ctypes.c_uint32),
        ("osd_height", ctypes.c_uint32),
    ]


class DoviCtrlOutput(ctypes.Structure):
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


class CleanDoviTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        res = subprocess.run(
            ["make", "all", "test"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(
                f"make all test failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
            )
        cls.lib = ctypes.CDLL(str(SHLIB_PATH))
        cls.lib.dovi_rpu_parse.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_size_t,
            ctypes.c_uint32,
            ctypes.POINTER(DoviRpuParsed),
        ]
        cls.lib.dovi_rpu_parse.restype = ctypes.c_int
        cls.lib.dovi_rpu_to_comp_cfg.argtypes = [
            ctypes.POINTER(DoviRpuParsed),
            ctypes.POINTER(DoviCompCfg),
        ]
        cls.lib.dovi_rpu_to_comp_cfg.restype = ctypes.c_int
        cls.lib.dovi_rpu_to_dm_bytes.argtypes = [
            ctypes.POINTER(DoviDmData),
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_size_t,
        ]
        cls.lib.dovi_rpu_to_dm_bytes.restype = ctypes.c_int
        cls.lib.dovi_parse_vsvdb.argtypes = [
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_size_t,
            ctypes.POINTER(DoviVsvdbInfo),
        ]
        cls.lib.dovi_parse_vsvdb.restype = ctypes.c_int
        cls.lib.dovi_control_path.argtypes = [
            ctypes.POINTER(DoviCtrlInput),
            ctypes.POINTER(DoviCtrlOutput),
        ]
        cls.lib.dovi_control_path.restype = ctypes.c_int
        cls.lib.dovi_build_vsif.argtypes = [
            ctypes.POINTER(DoviVsvdbInfo),
            ctypes.POINTER(DoviVsifParam),
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_size_t,
        ]
        cls.lib.dovi_build_vsif.restype = ctypes.c_int

    def test_abi_struct_sizes(self):
        self.assertEqual(ctypes.sizeof(DoviCompCfg), 0x708)
        self.assertEqual(ctypes.sizeof(DoviComposerReg), 0x2B4)
        self.assertEqual(ctypes.sizeof(DoviDmReg1), 0x6C)
        self.assertEqual(ctypes.sizeof(DoviDmReg2), 0x60)
        self.assertEqual(ctypes.sizeof(DoviDmReg3), 0x68)
        self.assertEqual(ctypes.sizeof(DoviDmLut), 0x1400)
        self.assertEqual(ctypes.sizeof(DoviMdReg3), 0x804)
        self.assertEqual(ctypes.sizeof(DoviHdr10InfoFrame), 29)

    def test_retained_profile7_fel_vector_and_control_path(self):
        if not FEL_VECTOR_PATH.exists() or not FEL_OBSERVED_PATH.exists():
            self.skipTest("Retained fmw/3qp oracle artifacts not present")

        raw = FEL_VECTOR_PATH.read_bytes()
        self.assertEqual(len(raw), 140)
        obs = json.loads(FEL_OBSERVED_PATH.read_text())["parsed"]

        # Test bare (0x19), Amlogic 5-byte (00 00 00 01 19), and HEVC UNSPEC62 (00 00 00 01 7c 01 19)
        for prefix in [b"", b"\x00\x00\x00\x01", b"\x00\x00\x00\x01\x7c\x01"]:
            framed = prefix + raw
            buf = (ctypes.c_uint8 * len(framed))(*framed)
            parsed = DoviRpuParsed()
            rc = self.lib.dovi_rpu_parse(
                None, buf, len(framed), 0x3, ctypes.byref(parsed)
            )
            self.assertEqual(rc, 0)
            self.assertTrue(parsed.crc32_valid)
            self.assertEqual(parsed.crc32_stored, obs["rpu_data_crc32"])
            self.assertEqual(parsed.crc32_computed, 0xFA8325A0)
            self.assertFalse(parsed.mel_detected)
            self.assertFalse(parsed.header.disable_residual_flag)

        # Match every header field against libdovi 3.4.0 observed.json
        h = parsed.header
        oh = obs["header"]
        self.assertEqual(h.rpu_nal_prefix, oh["rpu_nal_prefix"])
        self.assertEqual(h.rpu_type, oh["rpu_type"])
        self.assertEqual(h.rpu_format, oh["rpu_format"])
        self.assertEqual(h.vdr_rpu_profile, oh["vdr_rpu_profile"])
        self.assertEqual(h.vdr_rpu_level, oh["vdr_rpu_level"])
        self.assertEqual(h.coefficient_log2_denom, oh["coefficient_log2_denom"])
        self.assertEqual(h.bl_bit_depth_minus8, oh["bl_bit_depth_minus8"])
        self.assertEqual(h.el_bit_depth_minus8, oh["el_bit_depth_minus8"])
        self.assertEqual(h.vdr_bit_depth_minus8, oh["vdr_bit_depth_minus8"])
        self.assertEqual(
            h.el_spatial_resampling_filter_flag,
            oh["el_spatial_resampling_filter_flag"],
        )

        # Match mapping & FEL NLQ fields
        m = parsed.mapping
        onlq = obs["rpu_data_mapping"]["nlq"]
        for c in range(3):
            self.assertEqual(m.num_pivots[c], 2)
            self.assertEqual(m.pred_pivot_value[c][0], 0)
            self.assertEqual(m.pred_pivot_value[c][1], 1023)
            self.assertEqual(m.poly_coef_int[c][0][0], 0)
            self.assertEqual(m.poly_coef_int[c][0][1], 1)
            self.assertEqual(m.nlq_offset[c], onlq["nlq_offset"][c])
            self.assertEqual(m.vdr_in_max[c], onlq["vdr_in_max"][c])
            self.assertEqual(
                m.linear_deadzone_slope[c], onlq["linear_deadzone_slope"][c]
            )
            self.assertEqual(
                m.linear_deadzone_threshold[c], onlq["linear_deadzone_threshold"][c]
            )

        # Match DM fields
        odm = obs["vdr_dm_data"]
        for i in range(9):
            self.assertEqual(parsed.dm.ycc_to_rgb_coef[i], odm[f"ycc_to_rgb_coef{i}"])
            self.assertEqual(parsed.dm.rgb_to_lms_coef[i], odm[f"rgb_to_lms_coef{i}"])
        for i in range(3):
            self.assertEqual(
                parsed.dm.ycc_to_rgb_offset[i], odm[f"ycc_to_rgb_offset{i}"]
            )
        self.assertEqual(parsed.dm.signal_eotf, 65535)
        self.assertEqual(parsed.dm.signal_bit_depth, 12)
        self.assertEqual(parsed.dm.source_min_pq, 0)
        self.assertEqual(parsed.dm.source_max_pq, 4095)
        self.assertEqual(parsed.dm.source_diagonal, 42)

        # Verify 1,800-byte composer config ABI and 71-byte DM output
        cfg = DoviCompCfg()
        self.assertEqual(
            self.lib.dovi_rpu_to_comp_cfg(ctypes.byref(parsed), ctypes.byref(cfg)), 0
        )
        self.assertEqual(cfg.rpu_bl_bit_depth, 10)
        self.assertEqual(cfg.rpu_el_bit_depth, 10)
        self.assertEqual(cfg.rpu_vdr_bit_depth, 12)
        self.assertEqual(cfg.disable_residual_flag, 0)
        for c in range(3):
            self.assertEqual(cfg.nlq_offset[c], 512)
            self.assertEqual(cfg.nlq_coeff[c][0], 8192)     # slope
            self.assertEqual(cfg.nlq_coeff[c][1], 4194304)  # vdr_in_max
            self.assertEqual(cfg.nlq_coeff[c][2], 4096)     # threshold

        dm_out = (ctypes.c_uint8 * 128)()
        dm_len = self.lib.dovi_rpu_to_dm_bytes(
            ctypes.byref(parsed.dm), dm_out, len(dm_out)
        )
        self.assertEqual(dm_len, 71)
        self.assertEqual(dm_out[0], 0x00)
        self.assertEqual(dm_out[1], 0x01)
        self.assertEqual(dm_out[70], 0x00)

        # Run full TV-led control path on this FEL frame
        vsvdb_bytes = bytes(
            [0xEB, 0x01, 0x46, 0xD0, 0x00, 0x45, 0x02, 0x7A, 0x5C, 0x80, 0xA8, 0x35]
        )
        vsvdb_arr = (ctypes.c_uint8 * len(vsvdb_bytes))(*vsvdb_bytes)
        cin = DoviCtrlInput(
            src_format=0,
            dst_format=0,
            video_width=3840,
            video_height=2160,
            vout_width=3840,
            vout_height=2160,
            use_ll_flag=False,
            ll_rgb_desired=False,
            el_enabled=True,
            el_halfsize=True,
            dovi2hdr10_nomapping=False,
            rpu=ctypes.pointer(parsed),
            hdr10_in=None,
            vsvdb=vsvdb_arr,
            vsvdb_len=len(vsvdb_bytes),
            osd_width=1920,
            osd_height=1080,
        )
        cout = DoviCtrlOutput()
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        self.assertTrue(cout.el_active)
        self.assertEqual(cout.core3_op_mode, 5)  # YCC 12-bit tunneled over RGB8
        self.assertEqual(cout.comp_reg.vdr_resolution, 3840 | (2160 << 13))
        self.assertEqual(cout.comp_reg.bit_depth, 10 | (10 << 4) | (12 << 8))
        self.assertEqual(cout.comp_reg.el_nlq_offset_y, 512)
        self.assertEqual(cout.comp_reg.el_coefficient_y[0], 8192)
        self.assertEqual(cout.comp_reg.el_coefficient_y[1], 4194304)
        self.assertEqual(cout.comp_reg.el_coefficient_y[2], 4096)
        self.assertEqual(cout.dm_reg1.s_range, 4095)
        self.assertEqual(cout.dm_reg1.s_range_inverse, 0xFFFFFFFF // (4095 << 4))
        self.assertEqual(cout.dm_reg1.eotf, 1)
        self.assertEqual(cout.dm_lut1.tm_lut_s[0], 0x08001000)
        self.assertEqual(cout.dm_lut1.sm_lut_i[255], 0x08001000)
        # TV-LED mode=5 synthesizes output IPT DM (+11B L1 +7B L254 -> 89B total)
        self.assertEqual(cout.dm_bytes_len, 89)
        self.assertEqual(cout.dm_bytes[60], 12)
        self.assertEqual(cout.dm_bytes[61], 2)  # IPT
        self.assertEqual(cout.dm_bytes[63], 1)  # full-range
        self.assertEqual(cout.dm_bytes[70], 2)  # L1 + L254
        self.assertEqual(cout.dm_bytes[74], 6)  # L1 payload length
        self.assertEqual(cout.dm_bytes[75], 1)  # L1 level
        self.assertEqual(cout.dm_bytes[86], 254)  # L254 level
        self.assertEqual(cout.md_reg3.size, (89 + 2) // 4 + 1)
        self.assertEqual(cout.md_reg3.raw_metadata[0], (89 << 8) | 0x00)
        self.assertEqual(cout.core3_diag_ctrl, 0)
        self.assertEqual(cout.dm_reg3.d2c_coeff1, 0x011A4000)
        self.assertEqual(cout.dm_reg3.b2a_coeff1, 0xFE8B42E8)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x06660666)
        self.assertEqual(cout.vsif_len, 31)
        # PB4: [7:5]=src_dm_version(0), bit1=DV_signal(1), bit0=low_latency(0) -> 0x02
        self.assertEqual(cout.vsif_buf[7], 0x02)
        self.assertEqual(cout.vsif_buf[8], 0x00)
        self.assertEqual(cout.vsif_buf[9], 0x00)

        # When el_enabled=False on a FEL RPU, EL NLQ registers must be zeroed
        cin.el_enabled = False
        cout_noel = DoviCtrlOutput()
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout_noel)), 0
        )
        self.assertFalse(cout_noel.el_active)
        self.assertEqual(cout_noel.comp_reg.el_nlq_offset_y, 0)
        self.assertEqual(cout_noel.comp_reg.el_nlq_offset_u, 0)
        self.assertEqual(cout_noel.comp_reg.el_nlq_off_v, 0)
        self.assertEqual(list(cout_noel.comp_reg.el_coefficient_y), [0, 0, 0])
        self.assertEqual(list(cout_noel.comp_reg.el_coefficient_u), [0, 0, 0])
        self.assertEqual(list(cout_noel.comp_reg.el_coefficient_v), [0, 0, 0])
        self.assertEqual(sum(cout.vsif_buf[: cout.vsif_len]) & 0xFF, 0)

        # Also test LLDV 12-bit YCbCr 4:2:2 tone-mapping path
        cin.dst_format = 3  # FORMAT_DOVI_LL
        cin.use_ll_flag = True
        cin.ll_rgb_desired = False
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        self.assertTrue(cout.dovi_ll_enable)
        self.assertEqual(cout.core3_op_mode, 2)
        self.assertEqual(cout.core3_diag_ctrl, 0x20)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x4A411CC5)
        self.assertEqual(cout.dm_reg3.output_range1, 0x00010000)
        # LLDV PB4: [7:5]=src_dm_version(0), bit1=DV_signal(1), bit0=low_latency(1) -> 0x03
        self.assertEqual(cout.vsif_len, 31)
        self.assertEqual(cout.vsif_buf[7], 0x03)
        self.assertEqual(cout.vsif_buf[8], 0x00)
        self.assertEqual(cout.vsif_buf[9], 0x00)
        self.assertEqual(sum(cout.vsif_buf[: cout.vsif_len]) & 0xFF, 0)
        # Verify tone curve is monotonically non-decreasing and rolls off below 4095
        unpacked = []
        for w in cout.dm_lut1.tm_lut_i:
            unpacked.append(w & 0x7FFF)
            unpacked.append((w >> 15) & 0x7FFF)
        self.assertEqual(len(unpacked), 512)
        self.assertTrue(all(unpacked[i] <= unpacked[i + 1] for i in range(511)))
        self.assertLessEqual(unpacked[-1], cout.vsvdb.t_max_pq)

    def test_emulation_prevention_and_error_rejection(self):
        if FEL_VECTOR_PATH.exists():
            raw = FEL_VECTOR_PATH.read_bytes()
            # Insert a valid H.265 00 00 03 emulation prevention byte after the first 00 00
            idx = raw.find(b"\x00\x00", 1)
            self.assertGreater(idx, 0)
            escaped = raw[: idx + 2] + b"\x03" + raw[idx + 2 :]
            buf = (ctypes.c_uint8 * len(escaped))(*escaped)
            parsed = DoviRpuParsed()
            rc = self.lib.dovi_rpu_parse(
                None, buf, len(escaped), 0x3, ctypes.byref(parsed)
            )
            self.assertEqual(rc, 0)
            self.assertTrue(parsed.crc32_valid)

            # Corrupt a byte and verify CRC error rejection
            corrupt = bytearray(raw)
            corrupt[10] ^= 0x01
            cbuf = (ctypes.c_uint8 * len(corrupt))(*corrupt)
            rc = self.lib.dovi_rpu_parse(
                None, cbuf, len(corrupt), 0x1, ctypes.byref(parsed)
            )
            self.assertEqual(rc, -5)  # DOVI_RPU_ERR_CRC

        # Reject truncated & wrong-framing packets cleanly
        for bad in [b"", b"\x19\x00\x00", b"\x18\x00\x00\x00\x00\x80", b"\x19" + b"\x00" * 8]:
            buf = (ctypes.c_uint8 * max(1, len(bad)))(*bad) if bad else None
            parsed = DoviRpuParsed()
            rc = self.lib.dovi_rpu_parse(None, buf, len(bad), 0x1, ctypes.byref(parsed))
            self.assertLess(rc, 0)

    def test_vsvdb_versions_and_legacy_vsif(self):
        # Real LG OLED VSVDB v2 observed on AM6B+ (eb0146d000480a7e86607694)
        lg_v2 = bytes.fromhex("eb0146d000480a7e86607694")
        info = DoviVsvdbInfo()
        arr_lg = (ctypes.c_uint8 * len(lg_v2))(*lg_v2)
        self.assertEqual(
            self.lib.dovi_parse_vsvdb(arr_lg, len(lg_v2), ctypes.byref(info)), 0
        )
        self.assertTrue(info.valid)
        self.assertEqual(info.version, 2)
        self.assertEqual(info.dm_version, 4)
        self.assertTrue(info.supports_2160p60)
        self.assertEqual(info.v2_interface, 2)
        self.assertTrue(info.std_mode)
        self.assertTrue(info.low_latency)
        self.assertEqual(info.t_min_pq, 20)
        self.assertEqual(info.t_max_pq, 3030)
        self.assertAlmostEqual(info.rx / (1 << 26), 0.6796875, places=6)
        self.assertAlmostEqual(info.ry / (1 << 26), 0.3203125, places=6)
        self.assertAlmostEqual(info.gx / (1 << 26), 0.26171875, places=6)
        self.assertAlmostEqual(info.gy / (1 << 26), 0.6875, places=6)
        self.assertAlmostEqual(info.bx / (1 << 26), 0.1484375, places=6)
        self.assertAlmostEqual(info.by / (1 << 26), 0.046875, places=6)

        # VSVDB v1 12-byte low-latency=1 -> 31-byte Dolby VSIF
        v1_12 = bytes([0xEB, 0x01, 0x46, 0xD0, 0x00, 0x25, 0x12, 0x04, 0x01, 0x00, 0x00, 0x00])
        info = DoviVsvdbInfo()
        arr = (ctypes.c_uint8 * len(v1_12))(*v1_12)
        self.assertEqual(self.lib.dovi_parse_vsvdb(arr, len(v1_12), ctypes.byref(info)), 0)
        self.assertTrue(info.valid)
        self.assertEqual(info.version, 1)
        self.assertTrue(info.low_latency)

        cin_v1_ll = DoviCtrlInput(
            src_format=0,
            dst_format=0,
            video_width=1920,
            video_height=1080,
            vout_width=1920,
            vout_height=1080,
            use_ll_flag=False,
            ll_rgb_desired=False,
            el_enabled=False,
            el_halfsize=False,
            dovi2hdr10_nomapping=False,
            rpu=None,
            hdr10_in=None,
            vsvdb=arr,
            vsvdb_len=len(v1_12),
            osd_width=1920,
            osd_height=1080,
        )
        cout_v1 = DoviCtrlOutput()
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin_v1_ll), ctypes.byref(cout_v1)), 0
        )
        self.assertEqual(cout_v1.vsif_len, 31)
        self.assertEqual(bytes(cout_v1.vsif_buf[4:7]), b"\x46\xd0\x00")
        self.assertEqual(cout_v1.vsif_buf[7], 0x02)
        self.assertEqual(cout_v1.vsif_buf[8], 0x00)
        self.assertEqual(cout_v1.vsif_buf[9], 0x00)
        self.assertEqual(sum(cout_v1.vsif_buf[:31]) & 0xFF, 0)

        # VSVDB v1 12-byte low-latency=0 -> 28-byte legacy HDMI 1.4b VSIF
        v1_12_noll = bytes([0xEB, 0x01, 0x46, 0xD0, 0x00, 0x25, 0x12, 0x04, 0x00, 0x00, 0x00, 0x00])
        info_noll = DoviVsvdbInfo()
        arr_noll = (ctypes.c_uint8 * len(v1_12_noll))(*v1_12_noll)
        self.assertEqual(
            self.lib.dovi_parse_vsvdb(arr_noll, len(v1_12_noll), ctypes.byref(info_noll)), 0
        )
        self.assertTrue(info_noll.valid)
        self.assertEqual(info_noll.version, 1)
        self.assertEqual(info_noll.length, 12)
        self.assertFalse(info_noll.low_latency)
        cin_v1_ll.vsvdb = arr_noll
        cin_v1_ll.vsvdb_len = len(v1_12_noll)
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin_v1_ll), ctypes.byref(cout_v1)), 0
        )
        self.assertEqual(cout_v1.vsif_len, 28)
        self.assertEqual(bytes(cout_v1.vsif_buf[4:7]), b"\x03\x0c\x00")
        self.assertEqual(sum(cout_v1.vsif_buf[:28]) & 0xFF, 0)

        # LG OLED VSVDB v2 (dm_version=4) -> TV-LED PB4..6=0x02,0x00,0x00; LLDV PB4..6=0x03,0x00,0x00
        cin_v1_ll.vsvdb = arr_lg
        cin_v1_ll.vsvdb_len = len(lg_v2)
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin_v1_ll), ctypes.byref(cout_v1)), 0
        )
        self.assertEqual(cout_v1.vsif_len, 31)
        self.assertEqual(cout_v1.vsif_buf[7], 0x02)
        self.assertEqual(cout_v1.vsif_buf[8], 0x00)
        self.assertEqual(cout_v1.vsif_buf[9], 0x00)
        cin_v1_ll.dst_format = 3
        cin_v1_ll.use_ll_flag = True
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin_v1_ll), ctypes.byref(cout_v1)), 0
        )
        self.assertEqual(cout_v1.vsif_len, 31)
        self.assertEqual(cout_v1.vsif_buf[7], 0x03)
        self.assertEqual(cout_v1.vsif_buf[8], 0x00)
        self.assertEqual(cout_v1.vsif_buf[9], 0x00)

        # Direct dovi_build_vsif(): eff_tmax_pq packed only when backlight_ctrl_md_present != 0
        vp = DoviVsifParam(dolby_vision_signal=1, eff_tmax_pq=0x0BD6, backlight_ctrl_md_present=0)
        vbuf = (ctypes.c_uint8 * 32)()
        self.assertEqual(
            self.lib.dovi_build_vsif(ctypes.byref(cout_v1.vsvdb), ctypes.byref(vp), vbuf, 32), 31
        )
        self.assertEqual((vbuf[7], vbuf[8], vbuf[9]), (0x02, 0x00, 0x00))
        vp.backlight_ctrl_md_present = 1
        self.assertEqual(
            self.lib.dovi_build_vsif(ctypes.byref(cout_v1.vsvdb), ctypes.byref(vp), vbuf, 32), 31
        )
        self.assertEqual((vbuf[7], vbuf[8], vbuf[9]), (0x02, 0x8B, 0xD6))
        self.assertEqual(sum(vbuf[:31]) & 0xFF, 0)

        # VSVDB v0 22-byte (legacy standard TV-led only -> 28-byte HDMI 1.4b VSIF)
        v0_22 = bytes([0xF5, 0x01, 0x46, 0xD0, 0x00, 0x01] + [0x00] * 16)
        arr0 = (ctypes.c_uint8 * len(v0_22))(*v0_22)
        self.assertEqual(self.lib.dovi_parse_vsvdb(arr0, len(v0_22), ctypes.byref(info)), 0)
        self.assertEqual(info.version, 0)
        self.assertFalse(info.low_latency)

        cin = DoviCtrlInput(
            src_format=0,
            dst_format=0,
            video_width=1920,
            video_height=1080,
            vout_width=1920,
            vout_height=1080,
            use_ll_flag=False,
            ll_rgb_desired=False,
            el_enabled=False,
            el_halfsize=False,
            dovi2hdr10_nomapping=False,
            rpu=None,
            hdr10_in=None,
            vsvdb=arr0,
            vsvdb_len=len(v0_22),
            osd_width=1920,
            osd_height=1080,
        )
        cout = DoviCtrlOutput()
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        self.assertEqual(cout.vsif_len, 28)
        self.assertEqual(bytes(cout.vsif_buf[4:7]), b"\x03\x0c\x00")
        self.assertEqual(sum(cout.vsif_buf[:28]) & 0xFF, 0)

    def test_signal_bit_depth_clamp_safety(self):
        parsed = DoviRpuParsed()
        parsed.has_dm = True
        parsed.dm.signal_color_space = 0  # YUV
        parsed.dm.signal_bit_depth = 31
        parsed.dm.source_max_pq = 3079

        cin = DoviCtrlInput(
            src_format=0,
            dst_format=0,
            video_width=1920,
            video_height=1080,
            vout_width=1920,
            vout_height=1080,
            use_ll_flag=False,
            ll_rgb_desired=False,
            el_enabled=False,
            el_halfsize=False,
            dovi2hdr10_nomapping=False,
            rpu=ctypes.pointer(parsed),
            hdr10_in=None,
            vsvdb=None,
            vsvdb_len=0,
            osd_width=1920,
            osd_height=1080,
        )
        cout = DoviCtrlOutput()

        # SMPTE range clamped to 16-bit: min = 16<<8, span = 219<<8
        parsed.dm.signal_full_range_flag = 0
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        self.assertEqual(cout.dm_reg1.s_range & 0xFFFF, 219 << 8)
        self.assertEqual(cout.dm_reg1.s_range >> 16, 16 << 8)
        self.assertEqual(cout.dm_reg1.s_range_inverse, 0xFFFFFFFF // (219 << 8))

        # Full range clamped to 16-bit: min = 0, span = 65535
        parsed.dm.signal_full_range_flag = 1
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        self.assertEqual(cout.dm_reg1.s_range, 65535)
        self.assertEqual(cout.dm_reg1.s_range_inverse, 0xFFFFFFFF // 65535)

    def test_tm_lut_edge_cases_and_neutral_trim(self):
        # Verify LLDV control path with source fitting target + neutral L2 trim
        # stays identity within [t_min, t_max] instead of stretching to t_max.
        parsed = DoviRpuParsed()
        parsed.has_dm = True
        parsed.dm.signal_color_space = 0
        parsed.dm.signal_bit_depth = 12
        parsed.dm.signal_full_range_flag = 1
        parsed.dm.source_min_pq = 62
        parsed.dm.source_max_pq = 3079
        parsed.dm.num_ext_blocks = 1
        # L2 trim targeting 3696 PQ with neutral 2048 controls
        blk = parsed.dm.ext_blocks[0]
        blk.level = 2
        blk.length = 14
        vals = [3696, 2048, 2048, 2048, 2048, 2048, 2048]
        for idx, val in enumerate(vals):
            blk.payload[2 * idx] = (val >> 8) & 0xFF
            blk.payload[2 * idx + 1] = val & 0xFF

        # VSVDB v2 with t_min_pq=60 (code 3 -> 3*20=60), t_max_pq=3680 (code 25 -> 2055+25*65=3680)
        vsvdb_hi = bytes([0xEB, 0x01, 0x46, 0xD0, 0x00, 0x45, 0x18, 0xCA, 0x5C, 0x80, 0xA8, 0x35])
        vsvdb_arr = (ctypes.c_uint8 * len(vsvdb_hi))(*vsvdb_hi)
        cin = DoviCtrlInput(
            src_format=0,
            dst_format=3,  # FORMAT_DOVI_LL
            video_width=3840,
            video_height=2160,
            vout_width=3840,
            vout_height=2160,
            use_ll_flag=True,
            ll_rgb_desired=False,
            el_enabled=False,
            el_halfsize=False,
            dovi2hdr10_nomapping=False,
            rpu=ctypes.pointer(parsed),
            hdr10_in=None,
            vsvdb=vsvdb_arr,
            vsvdb_len=len(vsvdb_hi),
            osd_width=1920,
            osd_height=1080,
        )
        cout = DoviCtrlOutput()
        self.assertEqual(
            self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0
        )
        # Exact identity ramp: i=374 (16*187=2992) -> word 187 low 15 bits
        self.assertEqual(cout.dm_lut1.tm_lut_i[187] & 0x7FFF, 2992)
        self.assertEqual(cout.dm_lut1.tm_lut_i[204] & 0x7FFF, 3264)
        self.assertEqual(cout.dm_lut1.tm_lut_s[187], 0x08001000)

    def test_core3_modes_and_output_ipt_dm(self):
        parsed = DoviRpuParsed()
        parsed.has_dm = True
        parsed.dm.signal_color_space = 0  # YCbCr input (P8/P7)
        parsed.dm.signal_bit_depth = 12
        parsed.dm.signal_full_range_flag = 1
        parsed.dm.source_min_pq = 0
        parsed.dm.source_max_pq = 3079
        parsed.dm.source_diagonal = 42
        parsed.dm.ycc_to_rgb_offset[0] = 0x01000000
        parsed.dm.ycc_to_rgb_offset[1] = 0x08000000
        parsed.dm.ycc_to_rgb_offset[2] = 0x08000000
        bt2020_lms = (7222, 8771, 390, 2654, 12430, 1300, 0, 422, 15962)
        for idx, val in enumerate(bt2020_lms):
            parsed.dm.rgb_to_lms_coef[idx] = val

        vsvdb_lg = bytes.fromhex("eb0146d000480a7e86607694")
        vsvdb_arr = (ctypes.c_uint8 * len(vsvdb_lg))(*vsvdb_lg)
        cin = DoviCtrlInput(
            src_format=0,
            dst_format=0,
            video_width=3840,
            video_height=2160,
            vout_width=3840,
            vout_height=2160,
            use_ll_flag=False,
            ll_rgb_desired=False,
            el_enabled=False,
            el_halfsize=False,
            dovi2hdr10_nomapping=False,
            rpu=ctypes.pointer(parsed),
            hdr10_in=None,
            vsvdb=vsvdb_arr,
            vsvdb_len=len(vsvdb_lg),
            osd_width=3840,
            osd_height=2160,
        )
        cout = DoviCtrlOutput()

        # 1. TV-LED mode=5: ICtCp_DM VPP interchange + synthesized output IPT DM with L1+L254
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.core3_op_mode, 5)
        self.assertEqual(cout.core3_diag_ctrl, 0)
        self.assertFalse(cout.core3_bypass_omap)
        # Golden Core 1A YCbCr s_range=FULL + frame_fmt=SMPTE (off_y != 0) & CT(0.04) Q15 a2b
        self.assertEqual(cout.dm_reg1.s_range, 0x00000FFF)
        self.assertEqual(cout.dm_reg1.s_range_inverse, 0x00010010)
        self.assertEqual(cout.dm_reg1.frame_fmt1, 0x0012B404)
        self.assertEqual(cout.dm_reg1.frame_fmt2, 0x08000100)
        self.assertEqual(cout.dm_reg1.a2b_coeff1, 0x430F34BD)
        self.assertEqual(cout.dm_reg1.a2b_coeff2, 0x15550833)
        self.assertEqual(cout.dm_reg1.a2b_coeff3, 0x0E745C36)
        self.assertEqual(cout.dm_reg1.a2b_coeff4, 0x09A90316)
        self.assertEqual(cout.dm_reg1.a2b_coeff5, 0x000F7341)
        self.assertEqual(cout.dm_reg1.c2d_coeff1, 0x08000800)
        self.assertEqual(cout.dm_reg1.c2d_coeff5, 0x000CFDE1)
        # Golden Core 2A SDR BT.709 Q15 a2b + ICtCp_DM Q12 c2d
        self.assertEqual(cout.dm_reg2.a2b_coeff1, 0x4FC025DB)
        self.assertEqual(cout.dm_reg2.a2b_coeff5, 0x000F6775)
        self.assertEqual(cout.dm_reg2.c2d_coeff1, 0x08000800)
        self.assertEqual(cout.dm_reg2.c2d_coeff5, 0x000CFDE1)
        self.assertEqual(cout.dm_lut1.tm_lut_i[255], 0x07FC0FF0)
        # Golden Core 3 ICtCp_DM d2c + TV-LED b2a + IPT rgb2yuv
        self.assertEqual(cout.dm_reg3.d2c_coeff1, 0x011A4000)
        self.assertEqual(cout.dm_reg3.d2c_coeff2, 0x4000071B)
        self.assertEqual(cout.dm_reg3.d2c_coeff3, 0xF8E5FEE6)
        self.assertEqual(cout.dm_reg3.d2c_coeff4, 0x47AF4000)
        self.assertEqual(cout.dm_reg3.d2c_coeff5, 0x000EEB7B)
        self.assertEqual(cout.dm_reg3.b2a_coeff1, 0xFE8B42E8)
        self.assertEqual(cout.dm_reg3.b2a_coeff5, 0x000E42E9)
        self.assertEqual(cout.dm_reg3.eotf_param1, 0x00000000)
        self.assertEqual(cout.dm_reg3.eotf_param2, 0x9C400000)
        self.assertEqual(cout.dm_reg3.ipt_scale, 0x0FFF)
        self.assertEqual(cout.dm_reg3.ipt_off1, 0)
        self.assertEqual(cout.dm_reg3.ipt_off2, 0x0800)
        self.assertEqual(cout.dm_reg3.ipt_off3, 0x0800)
        self.assertEqual(cout.dm_reg3.output_range1, 0x0000FFF0)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x06660666)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg5, 0x000CED65)
        self.assertEqual(cout.dm_reg3.rgb2yuv_off0, 0)
        self.assertEqual(cout.dm_reg3.rgb2yuv_off1, 0x0800)
        self.assertEqual(cout.dm_reg3.rgb2yuv_off2, 0x0800)
        # 71B header + 11B L1 + 7B L254 = 89B; output DM must be 12-bit full-range IPT
        # with col-0 ipt_to_lms = 8194 (0x2002) and inv(CT(0.02)) = 17080 (0x42b8), -348 (0xfea4)
        self.assertEqual(cout.dm_bytes_len, 89)
        self.assertEqual((cout.dm_bytes[2], cout.dm_bytes[3]), (0x20, 0x02))
        self.assertEqual((cout.dm_bytes[32], cout.dm_bytes[33]), (0x42, 0xB8))
        self.assertEqual((cout.dm_bytes[34], cout.dm_bytes[35]), (0xFE, 0xA4))
        self.assertEqual(cout.dm_bytes[60], 12)
        self.assertEqual(cout.dm_bytes[61], 2)
        self.assertEqual(cout.dm_bytes[62], 1)
        self.assertEqual(cout.dm_bytes[63], 1)
        self.assertEqual(cout.md_reg3.raw_metadata[16], 0x00010102)
        self.assertEqual(cout.dm_bytes[70], 2)
        self.assertEqual(cout.dm_bytes[74], 6)
        self.assertEqual(cout.dm_bytes[75], 1)
        self.assertEqual(cout.dm_bytes[86], 254)
        self.assertEqual(cout.md_reg3.size, 23)

        # 2. TV-LED with rpu=NULL still synthesizes valid default IPT output DM (L1 + L254)
        cin.rpu = None
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.dm_bytes_len, 89)
        self.assertEqual(cout.dm_bytes[61], 2)
        self.assertEqual(cout.dm_bytes[70], 2)
        self.assertEqual(cout.dm_bytes[75], 1)
        # Default source_min_pq=0, source_max_pq=3079, avg_pq=1539
        self.assertEqual((cout.dm_bytes[76] << 8) | cout.dm_bytes[77], 0)
        self.assertEqual((cout.dm_bytes[78] << 8) | cout.dm_bytes[79], 3079)
        self.assertEqual((cout.dm_bytes[80] << 8) | cout.dm_bytes[81], 1539)
        self.assertEqual(cout.dm_bytes[86], 254)
        self.assertEqual(cout.md_reg3.size, 23)
        cin.rpu = ctypes.pointer(parsed)

        # 3. LLDV YUV422: mode=2, DIAG_CTRL=0x20, LG OLED VSVDB gamut b2a & Q18 clamp, Q15 BT.2020 rgb2yuv
        cin.dst_format = 3
        cin.use_ll_flag = True
        cin.ll_rgb_desired = False
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.core3_op_mode, 2)
        self.assertEqual(cout.core3_diag_ctrl, 0x20)
        self.assertEqual(cout.dm_reg3.eotf_param1, 0x000000A7)
        self.assertEqual(cout.dm_reg3.eotf_param2, 0x0DFC4017)
        self.assertEqual(cout.dm_reg3.b2a_coeff2, 0xEF35012D)
        self.assertEqual(cout.dm_reg3.b2a_coeff3, 0xFD0323C6)
        self.assertEqual(cout.dm_reg3.b2a_coeff5, 0x000C127D)
        self.assertEqual(cout.dm_reg3.ipt_scale, 0x0DB0)
        self.assertEqual(cout.dm_reg3.ipt_off1, 0x0100)
        self.assertEqual(cout.dm_reg3.output_range1, 0x00010000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x4A411CC5)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg5, 0x000FFB7E)

        # 4. LLDV RGB444: mode=2, DIAG_CTRL=0x03, Q0 identity rgb2yuv
        cin.ll_rgb_desired = True
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.core3_op_mode, 2)
        self.assertEqual(cout.core3_diag_ctrl, 0x03)
        self.assertEqual(cout.dm_reg3.ipt_scale, 0x0FFF)
        self.assertEqual(cout.dm_reg3.output_range1, 0x00010000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x00000001)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg2, 0x00000000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg3, 0x00000001)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg4, 0x00000000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg5, 0x00000001)

        # 5. HDR10: mode=2, DIAG_CTRL=0, BT.2020 DE_CT2LEFT b2a, 1000-nit clamp, Q15 BT.2020 rgb2yuv
        cin.dst_format = 1
        cin.use_ll_flag = False
        cin.ll_rgb_desired = False
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.core3_op_mode, 2)
        self.assertEqual(cout.core3_diag_ctrl, 0)
        self.assertEqual(cout.dm_reg3.eotf_param1, 0x00000000)
        self.assertEqual(cout.dm_reg3.eotf_param2, 0x0FA00000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x4A411CC5)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg5, 0x000FFB7E)

        # 6. SDR8: mode=4, DIAG_CTRL=0, BT.709 DE_CT2LEFT b2a, 0.15..100-nit clamp, Q15 BT.709 rgb2yuv
        cin.dst_format = 2
        self.assertEqual(self.lib.dovi_control_path(ctypes.byref(cin), ctypes.byref(cout)), 0)
        self.assertEqual(cout.core3_op_mode, 4)
        self.assertEqual(cout.core3_diag_ctrl, 0)
        self.assertEqual(cout.dm_reg3.eotf_param1, 0x0000999A)
        self.assertEqual(cout.dm_reg3.eotf_param2, 0x01900000)
        self.assertEqual(cout.dm_reg3.eotf_param2, 0x01900000)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg1, 0x4E531749)
        self.assertEqual(cout.dm_reg3.rgb2yuv_coeff_reg5, 0x000FFADC)


if __name__ == "__main__":
    unittest.main()
