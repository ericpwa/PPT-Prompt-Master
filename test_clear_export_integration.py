"""Integration: run real widgets and read the media file named by the download button."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from streamlit.runtime.memory_media_file_storage import MemoryMediaFileStorage
from streamlit.testing.v1 import AppTest


def test_clear_and_export():
    marker = "DD1225-Q7"
    samples = [marker, "AI 智慧零售", "現代資訊視覺"]
    files = {}
    real_url = MemoryMediaFileStorage.get_url

    def record(storage, file_id):
        url = real_url(storage, file_id)
        files[url] = storage.get_file(file_id)
        return url

    def check(step, expected=None):
        assert not app.exception
        assert len(app.download_button) == 1
        file = files[app.download_button[0].proto.url]
        assert (file.filename, file.mimetype) == ("InfoVis_Master_Prompt.md", "text/markdown")
        md = file.content.decode("utf-8")
        assert md.strip() == app.code[0].value.strip()
        raw = app.text_area[0].value
        preview = "\n".join(m.value for m in app.markdown)
        print(step, len(file.content), sha256(file.content).hexdigest(), "raw_length", len(raw))
        for tag in samples:
            assert all((tag in part) == (tag == expected) for part in (raw, preview, md)), step
        if expected is None:
            assert not raw and "Slide 1 標題預備中" in preview
            assert "請根據 NotebookLM 的來源文件" in md
        else:
            assert raw in md
        return file.content

    def press(label):
        next(b for b in app.button if label in b.label).click().run()

    with patch.object(MemoryMediaFileStorage, "get_url", record), \
            patch("socket.socket.connect", side_effect=AssertionError("offline")) as network:
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=15).run()
        initial = check("initial")
        app.text_area[0].input(marker + " 合成測試\n第二行：標點，甲乙").run()
        check("manual", marker)
        press("清空輸入內容")
        assert check("manual-clear") == initial
        app.download_button[0].click().run()
        assert check("download-rerun") == initial
        press("AI 商業提案募資")
        check("business", samples[1])
        press("知識教學與考點拆解")
        check("teaching", samples[2])
        press("清空輸入內容")
        assert check("sample-clear") == initial
        app.run()
        assert check("rerun") == initial
        network.assert_not_called()
