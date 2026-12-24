#!/usr/bin/env python3
"""
Suite de tests automatizados para YT-CLI (Linux CLI + Windows GUI).
Valida sintaxis, lógica de formatos, paridad de idiomas (i18n) y reglas de seguridad.
"""

import ast
import io
import json
import os
import py_compile
import queue
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOWS_DIR = os.path.join(REPO_ROOT, "windows")
LANG_DIR = os.path.join(REPO_ROOT, "lang")
BIN_CLI = os.path.join(REPO_ROOT, "bin", "yt-cli")
INSTALL_SH = os.path.join(REPO_ROOT, "install.sh")
UNINSTALL_SH = os.path.join(REPO_ROOT, "uninstall.sh")

if WINDOWS_DIR not in sys.path:
    sys.path.insert(0, WINDOWS_DIR)

import locales_data  # noqa: E402
import yt_cli_gui  # noqa: E402


class DummyVar:
    def __init__(self, val):
        self._val = val

    def get(self):
        return self._val


class TestYtCliSuite(unittest.TestCase):
    def test_python_compile(self):
        """Todos los módulos Python de windows/ compilan sin errores de sintaxis."""
        for fname in ("yt_cli_gui.py", "locales_data.py", "setup_binaries.py"):
            fpath = os.path.join(WINDOWS_DIR, fname)
            py_compile.compile(fpath, doraise=True)

    def test_bash_syntax(self):
        """Los scripts shell y paquetes de idioma pasan bash -n."""
        targets = [BIN_CLI, INSTALL_SH, UNINSTALL_SH]
        for fname in sorted(os.listdir(LANG_DIR)):
            if fname.endswith(".sh"):
                targets.append(os.path.join(LANG_DIR, fname))
        for path in targets:
            res = subprocess.run(["bash", "-n", path], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"Error de sintaxis en {path}: {res.stderr}")

    def test_windows_locales_completeness(self):
        """LANG_OPTIONS coincide con GUI_STRINGS y ningún idioma tiene claves faltantes o vacías."""
        option_codes = [code for code, _ in locales_data.LANG_OPTIONS]
        self.assertEqual(set(option_codes), set(locales_data.GUI_STRINGS.keys()))

        base_keys = set(locales_data.GUI_STRINGS["en"].keys())
        for code, strings in locales_data.GUI_STRINGS.items():
            missing = base_keys - set(strings.keys())
            self.assertFalse(missing, f"Faltan claves en locales_data[{code}]: {missing}")
            for k, v in strings.items():
                self.assertTrue(isinstance(v, str) and v.strip(), f"Valor vacío en {code}.{k}")

    def test_linux_lang_packs_structure(self):
        """Cada archivo lang/*.sh define LANG_CODE y LANG_NAME válidos, y en/es tienen paridad."""
        lang_keys = {}
        for fname in sorted(os.listdir(LANG_DIR)):
            if not fname.endswith(".sh"):
                continue
            code = fname[:-3]
            path = os.path.join(LANG_DIR, fname)
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn(f'LANG_CODE="{code}"', content, f"Falta LANG_CODE en {fname}")
            self.assertRegex(content, r'LANG_NAME="[^"]+"', f"Falta LANG_NAME en {fname}")
            keys = set(re.findall(r"^(MSG_[A-Z0-9_]+)=", content, flags=re.MULTILINE))
            lang_keys[code] = keys

        self.assertIn("en", lang_keys)
        self.assertIn("es", lang_keys)
        self.assertEqual(
            lang_keys["en"],
            lang_keys["es"],
            f"Desfase de claves entre en.sh y es.sh: {lang_keys['en'] ^ lang_keys['es']}",
        )

    def test_parse_duration_to_seconds(self):
        """parse_duration_to_seconds convierte correctamente formatos HH:MM:SS y MM:SS."""
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds("03:45"), 225)
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds("1:20:00"), 4800)
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds("42"), 42)
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds("--:--"), 0)
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds("NA"), 0)
        self.assertEqual(yt_cli_gui.parse_duration_to_seconds(""), 0)

    def test_format_string_h264_and_fallback(self):
        """get_format_string prioriza H.264 (avc1) y mantiene fallback /best para otros sitios."""
        gui_stub = yt_cli_gui.YtCliGUI.__new__(yt_cli_gui.YtCliGUI)
        gui_stub.var_quality = DummyVar("720")
        gui_stub.var_fps = DummyVar("30")
        fmt = gui_stub.get_format_string()
        self.assertIn("[vcodec^=avc1]", fmt)
        self.assertIn("[height<=720]", fmt)
        self.assertIn("[fps<=30]", fmt)
        self.assertTrue(fmt.endswith("/best"))

        gui_stub.var_quality = DummyVar("1080")
        gui_stub.var_fps = DummyVar("Auto")
        fmt_auto = gui_stub.get_format_string()
        self.assertIn("[height<=1080]", fmt_auto)
        self.assertNotIn("[fps<=", fmt_auto)
        self.assertTrue(fmt_auto.endswith("/best"))

    def test_cli_and_gui_cookie_handling(self):
        """Las cookies se delegan a yt-dlp (--cookies-from-browser) sin persistirlas en texto plano."""
        with open(BIN_CLI, "r", encoding="utf-8") as f:
            cli_src = f.read()
        with open(os.path.join(WINDOWS_DIR, "yt_cli_gui.py"), "r", encoding="utf-8") as f:
            gui_src = f.read()

        self.assertIn("--cookies-from-browser", cli_src)
        self.assertIn("--cookies-from-browser", gui_src)
        self.assertIn("--hwdec=auto-safe", cli_src)
        self.assertIn("--hwdec=d3d11va,dxva2,no", gui_src)
        self.assertIn("--hwdec=no", gui_src)
        self.assertIn("--vo=gpu,direct3d,sdl", gui_src)
        self.assertIn("--fps", cli_src)
        self.assertIn("MAX_FPS", cli_src)
        self.assertIn("best[height<=${target_h}]", cli_src)
        self.assertIn("bestvideo[height<=${height}]+bestaudio", cli_src)
        self.assertIn("YT-CLI v1.8", cli_src)
        self.assertIn("sponsorblock-mark=", cli_src)
        self.assertIn("sponsorblock-mark=", gui_src)

    def test_sponsorblock_profiles(self):
        """Los perfiles de SponsorBlock mapean correctamente a categorías yt-dlp."""
        gui_stub = yt_cli_gui.YtCliGUI.__new__(yt_cli_gui.YtCliGUI)
        gui_stub.sponsorblock_profile = "basic"
        self.assertEqual(gui_stub.get_sponsorblock_cats(), "sponsor,selfpromo")
        self.assertEqual(gui_stub.get_sponsorblock_cats("standard"), "sponsor,selfpromo,interaction,intro,outro")
        self.assertEqual(gui_stub.get_sponsorblock_cats("all"), "all")

    def test_build_trim_section(self):
        """build_trim_section valida rangos MM:SS y HH:MM:SS incluyendo duraciones largas."""
        self.assertEqual(yt_cli_gui.build_trim_section("00:00:00", "00:00:00"), "")
        self.assertEqual(yt_cli_gui.build_trim_section("00:00", "00:00"), "")
        self.assertEqual(yt_cli_gui.build_trim_section("01:15", "02:30"), "01:15-02:30")
        self.assertEqual(yt_cli_gui.build_trim_section("00:00:00", "12:00:00"), "00:00:00-12:00:00")
        with self.assertRaises(ValueError):
            yt_cli_gui.build_trim_section("02:00", "01:00")
        with self.assertRaises(ValueError):
            yt_cli_gui.build_trim_section("abc", "01:00")

    def test_gui_download_and_ux_fixes(self):
        """La GUI incluye Enter en tabla, conversión de carátula JPG para FLAC y sort por resolución."""
        with open(os.path.join(WINDOWS_DIR, "yt_cli_gui.py"), "r", encoding="utf-8") as f:
            gui_src = f.read()
        self.assertIn('self.tree.bind("<Return>"', gui_src)
        self.assertIn("--convert-thumbnails", gui_src)
        self.assertIn("res:{quality},fps:{fps},vcodec:h264", gui_src)
        self.assertIn("def open_help_dialog", gui_src)
        self.assertIn("--progress", gui_src)
        self.assertIn("--no-quiet", gui_src)
        self.assertIn("def toggle_downloads_view", gui_src)
        self.assertIn("def open_download_dir", gui_src)
        self.assertIn("def start_ytdlp_update", gui_src)
        self.assertIn('s["update_ytdlp"]', gui_src)
        self.assertIn("def clear_downloads_from_view", gui_src)
        self.assertIn('s["dl_clear_all"]', gui_src)
        self.assertNotIn("dialog.grab_set()", gui_src)
        self.assertIn("--dither=no", gui_src)
        self.assertIn("--log-file=", gui_src)
        self.assertIn("override_urls", gui_src)
        self.assertIn("timeout=3", gui_src)
        self.assertNotIn('self.current_lang == "en"', gui_src)
        self.assertIn("iconbitmap(default=ico_file)", gui_src)

        with open(os.path.join(WINDOWS_DIR, "locales_data.py"), "r", encoding="utf-8") as f:
            loc_src = f.read()
        self.assertNotIn("📝", loc_src)
        self.assertNotIn("🔄", loc_src)

        with open(os.path.join(WINDOWS_DIR, "setup_binaries.py"), "r", encoding="utf-8") as f:
            setup_src = f.read()
        self.assertNotIn("_create_unverified_context", setup_src)
        self.assertIn("create_default_context", setup_src)

    def test_terminate_process_tree_fallback(self):
        """terminate_process_tree intenta matar el proceso y usa terminate() si sigue vivo."""
        proc = mock.MagicMock()
        proc.pid = 4242
        proc.poll.return_value = None
        with mock.patch.object(yt_cli_gui.subprocess, "run", side_effect=subprocess.TimeoutExpired("taskkill", 3)):
            yt_cli_gui.terminate_process_tree(proc)
        proc.terminate.assert_called_once()

    def test_download_dir_persistence(self):
        """browse_folder guarda download_dir en settings.json para recordarlo al reiniciar."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_file = os.path.join(tmpdir, "settings.json")
            chosen_dir = os.path.join(tmpdir, "MisVideos")
            os.makedirs(chosen_dir, exist_ok=True)
            stub = self._make_worker_stub(tmpdir)
            stub.lbl_dest_path = mock.MagicMock()
            with mock.patch.object(yt_cli_gui, "get_settings_file", return_value=cfg_file), \
                    mock.patch.object(yt_cli_gui.filedialog, "askdirectory", return_value=chosen_dir):
                stub.browse_folder()
                loaded = yt_cli_gui.load_settings()
            self.assertEqual(stub.download_dir, chosen_dir)
            self.assertEqual(loaded.get("download_dir"), chosen_dir)

    def test_format_ytdlp_error(self):
        """format_ytdlp_error traduce bloqueos DPAPI de Chromium y HTTP 429 con guía clara."""
        dpapi = yt_cli_gui.format_ytdlp_error(
            "ERROR: Failed to decrypt with DPAPI. See https://github.com/yt-dlp/yt-dlp/issues/10927",
            is_en=False,
        )
        self.assertIn("Firefox", dpapi)
        self.assertIn("App-Bound Encryption", dpapi)
        err429 = yt_cli_gui.format_ytdlp_error("ERROR: HTTP Error 429: Too Many Requests", is_en=True)
        self.assertIn("429", err429)
        err_ll = yt_cli_gui.format_ytdlp_error("LoadLibrary: No se puede encontrar el mdulo especificado.", is_en=False)
        self.assertIn("VxKex", err_ll)
        self.assertEqual(yt_cli_gui.format_ytdlp_error("plain error", is_en=False), "plain error")

    def test_is_playlist_url(self):
        """is_playlist_url distingue URLs de playlist de vídeos individuales o enlaces ajenos."""
        self.assertTrue(yt_cli_gui.is_playlist_url("https://www.youtube.com/playlist?list=PL12345"))
        self.assertTrue(yt_cli_gui.is_playlist_url("https://youtube.com/watch?list=PL12345"))
        self.assertTrue(yt_cli_gui.is_playlist_url("https://music.youtube.com/playlist?list=PL12345"))
        self.assertFalse(yt_cli_gui.is_playlist_url("https://youtu.be/dQw4w9WgXcQ?list=PL12345"))
        self.assertFalse(yt_cli_gui.is_playlist_url("https://www.youtube.com/playlist?list="))
        self.assertFalse(yt_cli_gui.is_playlist_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL12345"))
        self.assertFalse(yt_cli_gui.is_playlist_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        self.assertFalse(yt_cli_gui.is_playlist_url("https://example.com/playlist?list=123"))

    def test_build_ffmpeg_local_trim_cmd(self):
        """build_ffmpeg_local_trim_cmd genera argumentos seguros para recorte local sin TLS."""
        cmd = yt_cli_gui.build_ffmpeg_local_trim_cmd("ffmpeg.exe", "in.mp4", "out.mp4", "00:01:00-00:02:30")
        self.assertEqual(
            cmd,
            [
                "ffmpeg.exe", "-y", "-ss", "60", "-t", "90",
                "-i", "in.mp4", "-map", "0", "-c", "copy",
                "-avoid_negative_ts", "make_zero", "out.mp4",
            ],
        )
        with self.assertRaises(ValueError):
            yt_cli_gui.build_ffmpeg_local_trim_cmd("ffmpeg.exe", "in.mp4", "out.mp4", "invalid")

    def _make_worker_stub(self, dl_dir):
        stub = yt_cli_gui.YtCliGUI.__new__(yt_cli_gui.YtCliGUI)
        stub.current_lang = "es"
        stub.msg_queue = queue.Queue()
        stub.active_process = "dl-sentinel"
        stub.search_process = None
        stub.is_cancelled = False
        stub._is_searching = False
        stub._is_downloading = False
        stub.download_dir = dl_dir
        stub.get_selected_cookie_browser = lambda: None
        return stub

    def test_search_worker_error_preserves_download_process_and_parses_na(self):
        """_search_worker aísla search_process, emite search_error en fallo y normaliza canales NA."""
        stub = self._make_worker_stub(tempfile.gettempdir())
        fake_err_proc = mock.MagicMock(returncode=1)
        fake_err_proc.communicate.return_value = ("", "ERROR: Private playlist")
        with mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=fake_err_proc):
            stub._search_worker("https://www.youtube.com/playlist?list=PLprivate", "25")
        self.assertEqual(stub.active_process, "dl-sentinel")
        self.assertIsNone(stub.search_process)
        msgs = [stub.msg_queue.get_nowait() for _ in range(stub.msg_queue.qsize())]
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0][0], "search_error")
        self.assertIn("Private playlist", msgs[0][1])

        fake_ok_proc = mock.MagicMock(returncode=0)
        fake_ok_proc.communicate.return_value = ("Video Demo\tNA\t03:20\tabc12345678\n", "")
        with mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=fake_ok_proc):
            stub._search_worker("demo", "15")
        kind, items = stub.msg_queue.get_nowait()
        self.assertEqual(kind, "search_done")
        self.assertEqual(items, [("Video Demo", "—", "03:20", "abc12345678")])

    def test_subtitles_worker_429_and_empty_srt(self):
        """_subtitles_worker detecta HTTP 429 y falla explícitamente si no se generó ningún .srt."""
        with tempfile.TemporaryDirectory() as tmpdir:
            stub = self._make_worker_stub(tmpdir)
            proc_429 = mock.MagicMock(returncode=1)
            proc_429.stdout = io.StringIO("ERROR: Unable to download video subtitles for 'es': HTTP Error 429: Too Many Requests\n")
            with mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=proc_429):
                stub._subtitles_worker(["https://www.youtube.com/watch?v=dQw4w9WgXcQ"])
            msgs = [stub.msg_queue.get_nowait() for _ in range(stub.msg_queue.qsize())]
            err_msgs = [m for m in msgs if m[0] == "error"]
            self.assertTrue(err_msgs and "429" in err_msgs[0][1])
            self.assertEqual(msgs[-1][0], "download_error")

            stub_empty = self._make_worker_stub(tmpdir)
            proc_empty = mock.MagicMock(returncode=0)
            proc_empty.stdout = io.StringIO("[info] There are no subtitles for the requested languages\n")
            with mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=proc_empty):
                stub_empty._subtitles_worker(["https://www.youtube.com/watch?v=UbC7iRA_O3g"])
            msgs_empty = [stub_empty.msg_queue.get_nowait() for _ in range(stub_empty.msg_queue.qsize())]
            self.assertTrue(any(m[0] == "error" and "No hay subtítulos disponibles" in m[1] for m in msgs_empty))
            self.assertEqual(msgs_empty[-1][0], "download_error")

    def test_download_concurrency_guard(self):
        """start_download y start_subtitles_download bloquean lanzamientos simultáneos."""
        stub = self._make_worker_stub(tempfile.gettempdir())
        stub._is_downloading = True
        with mock.patch.object(yt_cli_gui.messagebox, "showinfo") as mock_info, \
                mock.patch.object(yt_cli_gui.threading, "Thread") as mock_thread:
            stub.start_download(override_items=[("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Test")])
            stub.start_subtitles_download()
        self.assertEqual(mock_info.call_count, 2)
        mock_thread.assert_not_called()

    def test_sort_tree_translates_column_labels(self):
        """sort_tree traduce el nombre de la columna y el sentido en todos los idiomas."""
        stub = self._make_worker_stub(tempfile.gettempdir())
        stub.sort_directions = {}
        stub.is_viewing_downloads = False
        stub._refresh_row_tags = lambda: None
        recorded = []
        stub.status_var = mock.MagicMock()
        stub.status_var.set.side_effect = recorded.append
        stub.tree = mock.MagicMock()
        stub.tree.get_children.return_value = ["i1", "i2"]
        stub.tree.set.side_effect = lambda k, col: "01:00" if k == "i1" else "02:00"

        stub.current_lang = "es"
        stub.sort_tree("duration")
        self.assertIn("Duración", recorded[-1])
        self.assertNotIn("'duration'", recorded[-1])

        stub.current_lang = "pt"
        stub.sort_tree("duration")
        self.assertIn("Duração", recorded[-1])
        self.assertIn("decrescente", recorded[-1])

        stub.is_viewing_downloads = True
        stub.current_lang = "en"
        stub.sort_tree("duration")
        self.assertIn("Status", recorded[-1])

    def test_all_gui_locales_placeholders_and_no_binary_i18n(self):
        """Todas las claves con placeholders coinciden entre idiomas y no queda lógica binaria ES/EN en YtCliGUI."""
        placeholder_re = re.compile(r"\{([a-zA-Z0-9_]+)\}")
        en_dict = locales_data.GUI_STRINGS["en"]
        for lang, lang_dict in locales_data.GUI_STRINGS.items():
            for key, en_val in en_dict.items():
                self.assertEqual(
                    set(placeholder_re.findall(lang_dict[key])),
                    set(placeholder_re.findall(en_val)),
                    f"Placeholders distintos en '{lang}.{key}'",
                )

        gui_path = os.path.join(WINDOWS_DIR, "yt_cli_gui.py")
        with open(gui_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=gui_path)

        gui_cls = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "YtCliGUI"
        )
        forbidden_names = {
            node.id for node in ast.walk(gui_cls)
            if isinstance(node, ast.Name) and node.id in ("is_en", "is_es")
        }
        self.assertEqual(forbidden_names, set(), f"Variables binarias detectadas en YtCliGUI: {forbidden_names}")

    def test_lyrics_lrclib_lua_and_path_resolution(self):
        """El script Lua de letras LRCLIB existe y get_lyrics_lua_path lo resuelve."""
        lua_path = yt_cli_gui.get_lyrics_lua_path()
        self.assertTrue(lua_path.endswith(os.path.join("mpv", "lyrics_lrclib.lua")))
        self.assertTrue(os.path.isfile(lua_path))
        with open(lua_path, "r", encoding="utf-8") as f:
            lua_src = f.read()
        self.assertIn("https://lrclib.net/api/get", lua_src)
        self.assertIn("sub-add", lua_src)

    def test_embed_lyrics_in_audio_helper(self):
        """_clean_lyrics_title limpia etiquetas y embed_lyrics_in_audio invoca ffmpeg con -c copy."""
        self.assertEqual(
            yt_cli_gui._clean_lyrics_title("Artist - Song (Official Video) [HD]"),
            "Artist - Song",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            mp3_path = os.path.join(tmpdir, "Artist - Song.mp3")
            with open(mp3_path, "wb") as f:
                f.write(b"ID3dummy")
            tmp_out = f"{mp3_path}.ytcli_tmp.mp3"

            def fake_run(cmd, **kwargs):
                with open(tmp_out, "wb") as out_f:
                    out_f.write(b"ID3updated")
                return mock.MagicMock(returncode=0)

            with mock.patch.object(yt_cli_gui, "fetch_lrclib_lyrics", return_value=("Line 1\nLine 2", "[00:01.00]Line 1")), \
                    mock.patch.object(yt_cli_gui.subprocess, "run", side_effect=fake_run) as mock_run:
                ok = yt_cli_gui.embed_lyrics_in_audio(mp3_path, ffmpeg_cmd="ffmpeg")
            self.assertTrue(ok)
            called_cmd = mock_run.call_args[0][0]
            self.assertIn("-c", called_cmd)
            self.assertIn("copy", called_cmd)
            self.assertIn("lyrics=Line 1\nLine 2", called_cmd)
            with open(mp3_path, "rb") as f:
                self.assertEqual(f.read(), b"ID3updated")

    def test_parse_m3u_and_is_m3u_source(self):
        """parse_m3u_content extrae canales #EXTINF y rechaza esquemas inseguros."""
        m3u_sample = (
            "#EXTM3U\n"
            '#EXTINF:-1 group-title="News",Canal 24H\n'
            "https://example.com/live/24h.m3u8\n"
            "#EXTINF:-1,Bad Scheme\n"
            "javascript:alert(1)\n"
            "#EXTINF:-1,Radio Local\n"
            "http://stream.example.org/radio\n"
        )
        items = yt_cli_gui.parse_m3u_content(m3u_sample)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["title"], "Canal 24H")
        self.assertEqual(items[0]["channel"], "News")
        self.assertEqual(items[0]["duration"], "LIVE")
        self.assertEqual(items[0]["id"], "https://example.com/live/24h.m3u8")
        self.assertEqual(items[1]["channel"], "IPTV")
        self.assertTrue(yt_cli_gui.is_m3u_source("https://example.com/tv.m3u8?token=1"))
        self.assertTrue(yt_cli_gui.is_m3u_source("http://iptv.example.com/get.php?user=u&type=m3u_plus"))
        self.assertFalse(yt_cli_gui.is_m3u_source("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))

    def test_spotify_url_and_embed_parser(self):
        """parse_spotify_url y parse_spotify_embed_html extraen pistas sin spotdl."""
        self.assertEqual(
            yt_cli_gui.parse_spotify_url("https://open.spotify.com/intl-es/playlist/37i9dQZF1DXcBWIGoYBM5M?si=abc"),
            ("playlist", "37i9dQZF1DXcBWIGoYBM5M"),
        )
        self.assertEqual(
            yt_cli_gui.parse_spotify_url("spotify:track:4cOdK2wGLETKBW3PvgPWqT"),
            ("track", "4cOdK2wGLETKBW3PvgPWqT"),
        )
        self.assertFalse(yt_cli_gui.is_spotify_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))

        sample_html = (
            '<html><script id="__NEXT_DATA__" type="application/json">'
            '{"props":{"pageProps":{"state":{"data":{"entity":{"type":"playlist","trackList":['
            '{"title":"Mil Vidas","subtitle":"Nach","duration":251000}'
            ']}}}}}}</script></html>'
        )
        items = yt_cli_gui.parse_spotify_embed_html(sample_html)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Mil Vidas")
        self.assertEqual(items[0]["channel"], "Nach")
        self.assertEqual(items[0]["duration"], "4:11")
        self.assertEqual(items[0]["id"], "ytsearch1:Nach - Mil Vidas")

    def test_tray_unmap_noop_when_disabled(self):
        """_on_window_unmap no oculta la ventana si minimize_to_tray está desactivado."""
        stub = self._make_worker_stub(tempfile.gettempdir())
        stub.minimize_to_tray = False
        stub._tray_active = False
        stub.root = mock.MagicMock()
        stub._on_window_unmap(None)
        stub.root.withdraw.assert_not_called()

    def test_ci_workflow_packages_lyrics_lua(self):
        """El workflow de GitHub Actions incluye lyrics_lrclib.lua en PyInstaller."""
        wf_path = os.path.join(REPO_ROOT, ".github", "workflows", "build-windows.yml")
        with open(wf_path, "r", encoding="utf-8") as f:
            wf_src = f.read()
        self.assertTrue(
            "lyrics_lrclib.lua;mpv" in wf_src or "YT-CLI.spec" in wf_src,
            "build-windows.yml debe empaquetar assets/mpv/lyrics_lrclib.lua en YT-CLI.exe",
        )

    def test_tray_ctypes_and_lyrics_queue_guards(self):
        """Bandeja Win32 usa c_ssize_t/argtypes y las letras usan --sid=1 + --reset-on-next-file."""
        with open(os.path.join(WINDOWS_DIR, "yt_cli_gui.py"), "r", encoding="utf-8") as f:
            gui_src = f.read()
        self.assertIn("LRESULT = ctypes.c_ssize_t", gui_src)
        self.assertNotIn("WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_longlong", gui_src)
        self.assertIn("user32.DefWindowProcW.argtypes", gui_src)
        self.assertIn("wintypes.LPCWSTR(32512)", gui_src)
        self.assertIn('"--sid=1"', gui_src)
        self.assertIn('"--reset-on-next-file=sub-files"', gui_src)
        self.assertIn("override_track_meta", gui_src)

    def test_search_worker_channel_query_encoding(self):
        """_search_worker codifica con quote_plus las búsquedas @canal con espacios."""
        stub = self._make_worker_stub(tempfile.gettempdir())
        fake_proc = mock.MagicMock(returncode=0)
        fake_proc.communicate.return_value = ("Song\tMiCanal\t03:00\tabc12345678\n", "")
        with mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=fake_proc) as mock_popen:
            stub._search_worker("@MiCanal rock & pop", "10")
        called_cmd = mock_popen.call_args_list[0][0][0]
        self.assertEqual(
            called_cmd[-1],
            "https://www.youtube.com/@MiCanal/search?query=rock+%26+pop",
        )

    def test_tls_certifi_search_cancel_and_options_ui_guards(self):
        """Win7 usa certifi vía _urlopen_tls, búsquedas activan Detener y Opciones retiene StringVar."""
        wf_path = os.path.join(REPO_ROOT, ".github/workflows/build-windows.yml")
        with open(wf_path, "r", encoding="utf-8") as f:
            wf_src = f.read()
        self.assertIn("certifi", wf_src)

        with open(os.path.join(WINDOWS_DIR, "yt_cli_gui.py"), "r", encoding="utf-8") as f:
            gui_src = f.read()
        self.assertIn("def _urlopen_tls", gui_src)
        self.assertEqual(gui_src.count("urllib.request.urlopen("), 1)
        self.assertIn("dialog._var_lyrics_mode = var_lyrics_mode", gui_src)
        self.assertIn("cb_lyrics_mode.current(lyr_cur_idx)", gui_src)
        self.assertIn('"--no-border"', gui_src)

        stub = self._make_worker_stub(tempfile.gettempdir())
        stub.mpv_process = None
        stub.search_process = mock.MagicMock()
        stub.active_process = None
        stub._is_searching = True
        stub.btn_search = mock.MagicMock()
        stub.btn_cancel = mock.MagicMock()
        stub.btn_dl_video = mock.MagicMock()
        stub.btn_dl_audio = mock.MagicMock()
        stub.btn_extract_subs = mock.MagicMock()
        stub.prog_bar = mock.MagicMock()
        stub.status_var = mock.MagicMock()
        with mock.patch.object(yt_cli_gui, "terminate_process_tree") as mock_term:
            stub.cancel_process()
        mock_term.assert_called_once()
        self.assertIsNone(stub.search_process)
        self.assertFalse(stub._is_searching)

    def test_iptv_and_spotify_workers_emit_4tuple_rows_and_tab_select(self):
        """_iptv_worker y _spotify_worker emiten tuplas de 4 columnas y Tab/Espacio seleccionan filas."""
        with tempfile.TemporaryDirectory() as tmpdir:
            m3u_file = os.path.join(tmpdir, "test.m3u")
            with open(m3u_file, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n#EXTINF:-1 group-title=\"TV\",Canal Uno\nhttp://example.com/live.m3u8\n")
            stub = self._make_worker_stub(tmpdir)
            with mock.patch.object(yt_cli_gui, "load_settings", return_value={}), \
                    mock.patch.object(yt_cli_gui, "save_settings"):
                stub._iptv_worker(m3u_file)
            kind, rows = stub.msg_queue.get_nowait()
            self.assertEqual(kind, "search_done")
            self.assertEqual(rows, [("Canal Uno", "TV", "LIVE", "http://example.com/live.m3u8")])

        sp_html = (
            '<html><script id="__NEXT_DATA__" type="application/json">'
            '{"props":{"pageProps":{"state":{"data":{"entity":{"name":"Mix","trackList":['
            '{"title":"Tema 1","subtitle":"Artista\\u00a0Uno","duration":180000}'
            ']}}}}}}</script></html>'
        )
        fake_resp = mock.MagicMock()
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.read.return_value = sp_html.encode("utf-8")
        stub_sp = self._make_worker_stub(tempfile.gettempdir())
        with mock.patch.object(yt_cli_gui, "_urlopen_tls", return_value=fake_resp), \
                mock.patch.object(yt_cli_gui, "record_history_item"):
            stub_sp._spotify_worker("https://open.spotify.com/playlist/37i9dQZF1DX8kTuG4gvrVK")
        kind_sp, rows_sp = stub_sp.msg_queue.get_nowait()
        self.assertEqual(kind_sp, "search_done")
        self.assertEqual(rows_sp, [("Tema 1", "Artista Uno", "3:00", "ytsearch1:Artista Uno - Tema 1")])

        with open(os.path.join(WINDOWS_DIR, "yt_cli_gui.py"), "r", encoding="utf-8") as f:
            gui_src = f.read()
        self.assertIn('self.tree.bind("<Tab>"', gui_src)
        self.assertIn('self.tree.bind("<space>"', gui_src)
        self.assertIn("def on_tree_toggle_select", gui_src)

    def test_windows_lang_detection_and_youtube_playlist_history(self):
        """_detect_system_lang usa Win32 Locale/UI language y _search_worker/play_selected gestionan playlists YT."""
        import locale as py_locale
        fake_kernel32 = mock.MagicMock()
        fake_kernel32.GetUserDefaultLocaleName.return_value = 0
        fake_kernel32.GetUserDefaultUILanguage.return_value = 0x580A  # es-419 (no está en locale.windows_locale)
        fake_ctypes = mock.MagicMock()
        fake_ctypes.windll.kernel32 = fake_kernel32
        fake_ctypes.create_unicode_buffer.return_value = mock.MagicMock(value="")
        with mock.patch.object(yt_cli_gui, "IS_WINDOWS", True), \
                mock.patch.object(yt_cli_gui, "ctypes", fake_ctypes, create=True), \
                mock.patch.object(py_locale, "getlocale", return_value=(None, None)), \
                mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(yt_cli_gui._detect_system_lang({"es", "en", "fr"}), "es")

        fake_kernel32.GetUserDefaultLocaleName.return_value = 1
        fake_ctypes.create_unicode_buffer.return_value = mock.MagicMock(value="es-419")
        with mock.patch.object(yt_cli_gui, "IS_WINDOWS", True), \
                mock.patch.object(yt_cli_gui, "ctypes", fake_ctypes, create=True), \
                mock.patch.object(py_locale, "getlocale", return_value=(None, None)), \
                mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(yt_cli_gui._detect_system_lang({"es", "en", "fr"}), "es")

        stub = self._make_worker_stub(tempfile.gettempdir())
        fake_proc = mock.MagicMock()
        fake_proc.returncode = 0
        fake_proc.communicate.return_value = (
            (
                "Cancion 1\tArtista A\t3:10\tvideoId0001\tMi Playlist YT\n"
                "Cancion 2\tArtista B\t4:05\tvideoId0002\tMi Playlist YT\n"
            ),
            ""
        )
        pl_url = "https://www.youtube.com/playlist?list=PLtest12345"
        with mock.patch.object(yt_cli_gui, "get_binary_path", return_value="yt-dlp"), \
                mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=fake_proc), \
                mock.patch.object(yt_cli_gui, "record_history_item") as rec_mock:
            stub._search_worker(pl_url, "15")
        kind, items = stub.msg_queue.get_nowait()
        self.assertEqual(kind, "search_done")
        self.assertEqual(len(items), 2)
        rec_mock.assert_called_once_with("Playlist: Mi Playlist YT", "Artista A", "2", pl_url)

        fake_proc.communicate.return_value = ("Primer Tema\tNA\t2:50\tvideoId0003\tNA\n", "")
        with mock.patch.object(yt_cli_gui, "get_binary_path", return_value="yt-dlp"), \
                mock.patch.object(yt_cli_gui.subprocess, "Popen", return_value=fake_proc), \
                mock.patch.object(yt_cli_gui, "record_history_item") as rec_mock_na:
            stub._search_worker(pl_url, "15")
        stub.msg_queue.get_nowait()
        rec_mock_na.assert_called_once_with("Playlist: Primer Tema", "YouTube", "1", pl_url)

        play_stub = self._make_worker_stub(tempfile.gettempdir())
        play_stub.is_viewing_downloads = False
        play_stub.get_selected_urls = mock.MagicMock(return_value=[pl_url])
        play_stub._set_query_text = mock.MagicMock()
        play_stub.start_search = mock.MagicMock()
        yt_cli_gui.YtCliGUI.play_selected(play_stub)
        play_stub._set_query_text.assert_called_once_with(pl_url)
        play_stub.start_search.assert_called_once()

    def test_corrupt_settings_history_and_cli_unknown_flag(self):
        """load_settings/load_history_data normalizan JSON hostiles y bin/yt-cli rechaza flags desconocidos."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(yt_cli_gui, "get_config_dir", return_value=tmp):
            for payload in ("[]", "null", "123", '{"lang": 999, "theme": "neon", "sponsorblock": "yes"}'):
                with open(yt_cli_gui.get_settings_file(), "w", encoding="utf-8") as f:
                    f.write(payload)
                cfg = yt_cli_gui.load_settings()
                self.assertIsInstance(cfg, dict)
                self.assertIn(cfg["theme"], yt_cli_gui.THEMES)
                self.assertIn(cfg["lang"], {code for code, _ in yt_cli_gui.LANG_OPTIONS})
                self.assertIsInstance(cfg["sponsorblock"], bool)

            for payload in ("[]", "null", '{"enabled": true, "history": "oops", "max_items": "10"}'):
                with open(yt_cli_gui.get_history_file(), "w", encoding="utf-8") as f:
                    f.write(payload)
                yt_cli_gui.record_history_item("Video", "Canal", "1:00", "vid_safe_1")
                hdata = yt_cli_gui.load_history_data()
                self.assertIsInstance(hdata["history"], list)
                self.assertEqual(hdata["history"][0]["id"], "vid_safe_1")

        cli_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin", "yt-cli")
        res = subprocess.run(
            [cli_path, "--invalid-flag-xyz"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(res.returncode, 1)

        with tempfile.TemporaryDirectory() as tmp_hist, mock.patch.object(yt_cli_gui, "get_config_dir", return_value=tmp_hist):
            self.assertEqual(yt_cli_gui.load_history_data()["max_items"], 200)

        with open(cli_path, "r", encoding="utf-8") as f:
            cli_src = f.read()
        hist_block = cli_src.split("show_history_menu()", 1)[1].split("clear_history()", 1)[0]
        self.assertIn("--multi", hist_block)
        self.assertIn("record_history_batch", hist_block)
        self.assertIn("is_youtube_playlist_url", hist_block)
        self.assertIn("'max_items': 200", cli_src)
        self.assertIn("open_youtube_playlist()", cli_src)
        self.assertIn("__ALL_PLAYLIST__", cli_src)
        self.assertIn("__ALL_SPOTIFY__", cli_src)
        self.assertIn("ctrl-a:select-all", cli_src)
        self.assertIn("_print_download_summary", cli_src)
        self.assertIn("_playlist_had_new_files", cli_src)
        self.assertIn("_run_track_selector_loop", cli_src)
        self.assertIn("--ignore-errors", cli_src)
        self.assertIn("MSG_DL_PARTIAL", cli_src)
        self.assertIn("MSG_PLAYLIST_ALL_TEXT", cli_src)
        self.assertIn("--force-window=yes", cli_src)
        self.assertIn("mpv_rc", cli_src)
        self.assertIn('%(id)s\t%(playlist_title)s\t%(title)s', cli_src)

        pl_helper = "is_youtube_playlist_url()" + cli_src.split("is_youtube_playlist_url()", 1)[1].split("open_youtube_playlist()", 1)[0]
        res_pl = subprocess.run(
            [
                "bash", "-c",
                pl_helper + "\n"
                "is_youtube_playlist_url 'https://music.youtube.com/playlist?list=PL123' && echo PL_OK\n"
                "is_youtube_playlist_url 'https://www.youtube.com/watch?v=abc&list=PL123' || echo VID_SKIP\n"
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(res_pl.returncode, 0)
        self.assertIn("PL_OK", res_pl.stdout)
        self.assertIn("VID_SKIP", res_pl.stdout)

        with tempfile.TemporaryDirectory() as tmp_sh:
            sh_hist = os.path.join(tmp_sh, "history.json")
            with open(sh_hist, "w", encoding="utf-8") as f:
                f.write("null")
            batch_script = (
                f"HISTORY_FILE='{sh_hist}'; "
                "C_GREEN=''; C_RESET=''; MSG_HIST_ITEM_DELETED='ok'; MSG_HIST_CLEARED='cleared';\n"
                "record_history_batch()"
                + cli_src.split("record_history_batch()", 1)[1].split("# Ver y seleccionar del historial", 1)[0]
            )
            res_b = subprocess.run(
                ["bash", "-c", batch_script + '\nrecord_history_batch "Tema 1" "id1" "Tema 2" "id2"\ndelete_history_item "id1"'],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(res_b.returncode, 0)
            with open(sh_hist, "r", encoding="utf-8") as f:
                saved = json.load(f)
            self.assertEqual(saved["max_items"], 200)
            self.assertEqual([x["id"] for x in saved["history"]], ["id2"])

    def test_playlist_partial_detection_and_gui_queue_resilience(self):
        """_playlist_had_new_files detecta archivos nuevos y _download_worker continúa tras fallo parcial."""
        cli_path = os.path.join(REPO_ROOT, "bin", "yt-cli")
        with open(cli_path, "r", encoding="utf-8") as f:
            cli_src = f.read()

        helper_src = (
            "_playlist_had_new_files()"
            + cli_src.split("_playlist_had_new_files()", 1)[1].split("# 7. Descarga optimizada", 1)[0]
        )
        with tempfile.TemporaryDirectory() as tmp_dl:
            marker = os.path.join(tmp_dl, ".marker")
            with open(marker, "w", encoding="utf-8") as f:
                f.write("")
            res_empty = subprocess.run(
                ["bash", "-c", helper_src + f"\n_playlist_had_new_files '{tmp_dl}' '{marker}' && echo NEW || echo NONE"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(res_empty.returncode, 0)
            self.assertIn("NONE", res_empty.stdout)

            track_file = os.path.join(tmp_dl, "track.m4a")
            with open(track_file, "w", encoding="utf-8") as f:
                f.write("audio")
            os.utime(marker, (1000, 1000))
            os.utime(track_file, (2000, 2000))
            res_new = subprocess.run(
                ["bash", "-c", helper_src + f"\n_playlist_had_new_files '{tmp_dl}' '{marker}' && echo NEW || echo NONE"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(res_new.returncode, 0)
            self.assertIn("NEW", res_new.stdout)

        gui_path = os.path.join(REPO_ROOT, "windows", "yt_cli_gui.py")
        with open(gui_path, "r", encoding="utf-8") as f:
            gui_src = f.read()
        self.assertIn('if "list=" in url:', gui_src)
        self.assertIn('base_cmd.append("--ignore-errors")', gui_src)
        self.assertIn('{ok_count}/{len(urls)} OK', gui_src)

    def test_security_url_validation_atomic_json_and_cli_flags(self):
        """URLs no HTTP(S) se rechazan, JSON escribe atómicamente y CLI --help/--version responden sin colgarse."""
        import setup_binaries

        for bad_url in ("", "file:///etc/passwd", "ftp://example.com/a.zip", "javascript:alert(1)", "https:///sin-host"):
            with self.assertRaises(ValueError):
                yt_cli_gui._urlopen_tls(bad_url)
            with self.assertRaises(ValueError):
                setup_binaries._validate_http_url(bad_url)

        with tempfile.TemporaryDirectory() as tmp_atomic:
            target = os.path.join(tmp_atomic, "settings.json")
            yt_cli_gui._atomic_write_json(target, {"ok": True, "count": 1})
            with open(target, "r", encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"ok": True, "count": 1})

            with mock.patch.object(yt_cli_gui.json, "dump", side_effect=RuntimeError("disk full")):
                yt_cli_gui._atomic_write_json(target, {"ok": False})
            with open(target, "r", encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"ok": True, "count": 1})
            leftovers = [fn for fn in os.listdir(tmp_atomic) if fn != "settings.json"]
            self.assertEqual(leftovers, [])

        for flag in ("--help", "--version"):
            res = subprocess.run(
                [BIN_CLI, flag],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"{flag} falló con {res.returncode}: {res.stderr}")
            self.assertTrue(res.stdout.strip())

        lua_path = os.path.join(REPO_ROOT, "assets", "mpv", "lyrics_lrclib.lua")
        with open(lua_path, "r", encoding="utf-8") as f:
            lua_src = f.read()
        self.assertIn("SESSION_ID", lua_src)

        with open(BIN_CLI, "r", encoding="utf-8") as f:
            cli_src = f.read()
        self.assertIn("chap_fmt_args", cli_src)
        iptv_block = cli_src.split("open_iptv_playlist()", 1)[1].split("open_spotify_url()", 1)[0]
        self.assertIn("iptv_hist_pairs", iptv_block)
        self.assertIn("record_history_batch", iptv_block)

    def test_subtitles_worker_multi_resilience_and_recent_only_txt(self):
        """_subtitles_worker continúa tras fallo en cola múltiple y solo convierte SRT recientes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            old_srt = os.path.join(tmpdir, "viejo.srt")
            with open(old_srt, "w", encoding="utf-8") as f:
                f.write("1\n00:00:00,000 --> 00:00:01,000\nSub antiguo\n")
            os.utime(old_srt, (1000, 1000))

            stub = self._make_worker_stub(tmpdir)
            new_srt = os.path.join(tmpdir, "nuevo.srt")

            def _fake_popen(cmd, **kwargs):
                url = cmd[-1]
                proc = mock.MagicMock()
                if "fail" in url:
                    proc.returncode = 1
                    proc.stdout = io.StringIO("ERROR: HTTP Error 404: Not Found\n")
                else:
                    with open(new_srt, "w", encoding="utf-8") as sf:
                        sf.write("1\n00:00:01,000 --> 00:00:02,000\nHola mundo\n")
                    proc.returncode = 0
                    proc.stdout = io.StringIO("[download] 100%\n")
                return proc

            with mock.patch.object(yt_cli_gui.subprocess, "Popen", side_effect=_fake_popen):
                stub._subtitles_worker([
                    "https://www.youtube.com/watch?v=fail0000001",
                    "https://www.youtube.com/watch?v=good0000002",
                ])

            msgs = [stub.msg_queue.get_nowait() for _ in range(stub.msg_queue.qsize())]
            err_msgs = [m for m in msgs if m[0] == "error"]
            self.assertEqual(len(err_msgs), 1)
            self.assertIn("1/2 OK", err_msgs[0][1])
            self.assertFalse(os.path.exists(os.path.join(tmpdir, "viejo.txt")))
            new_txt = os.path.join(tmpdir, "nuevo.txt")
            self.assertTrue(os.path.isfile(new_txt))
            with open(new_txt, "r", encoding="utf-8") as tf:
                self.assertEqual(tf.read().strip(), "Hola mundo")


if __name__ == "__main__":
    unittest.main()
