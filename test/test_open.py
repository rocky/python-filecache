import io

import pytest

import pyficache


def test_open_keeps_one_version_during_iteration(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_bytes(b"first\r\n\r\nlast")
    with pyficache.open(path) as old:
        assert iter(old) is old
        assert next(old) == "first\n"
        pyficache.checkcache(str(path))
        path.write_text("replacement content\n")
        pyficache.checkcache(str(path))
        # Rechecking an unchanged file must not reinstate its previous version.
        pyficache.checkcache(str(path))
        with pyficache.open(path, "rt") as current:
            assert current.read() == "replacement content\n"
        pyficache.clear_file_cache(str(path))
        assert list(old) == ["\n", "last"]
    assert old.closed
    with pytest.raises(ValueError):
        old.read()


def test_open_reuses_cached_lines_with_independent_positions(tmp_path):
    path = tmp_path / "sample.py"
    path.write_text("first\nsecond\n")
    pyficache.getlines(str(path))
    path.unlink()
    try:
        with pyficache.open(path) as a, pyficache.open(str(path)) as b:
            assert a.read(2) == "fi"
            assert b.readline() == "first\n"
            assert a.readline() == "rst\n"
            assert b.readlines() == ["second\n"]
            assert a.read() == "second\n"
    finally:
        pyficache.clear_file_cache(str(path))
    with pytest.raises(FileNotFoundError):
        pyficache.open(path)


def test_open_empty_file_is_read_only(tmp_path):
    path = tmp_path / "empty.txt"
    path.touch()
    try:
        with pyficache.open(path) as reader:
            assert reader.readable() and not reader.writable()
            assert list(reader) == []
            with pytest.raises(io.UnsupportedOperation):
                reader.write("new")
            with pytest.raises(io.UnsupportedOperation):
                reader.writelines(["new"])
            with pytest.raises(io.UnsupportedOperation):
                reader.truncate()
    finally:
        pyficache.clear_file_cache(str(path))


@pytest.mark.parametrize("text", ["", "\n", "first\n\nlast"])
def test_open_keeps_line_boundaries_after_cache_check(tmp_path, text):
    path = tmp_path / "source.py"
    path.write_bytes(text.encode())
    name = str(path)
    try:
        pyficache.getlines(name)
        pyficache.checkcache(name)
        with pyficache.open(name) as reader:
            assert list(reader) == text.splitlines(keepends=True)
    finally:
        pyficache.clear_file_cache(name)


def test_open_accepts_remapped_names(tmp_path):
    path = tmp_path / "source.py"
    path.write_text("cached\n")
    alias = str(tmp_path / "alias.py")
    pyficache.remap_file(str(path), alias)
    try:
        with pyficache.open(alias) as reader:
            assert reader.name == alias
            assert reader.mode == "r"
            assert reader.read() == "cached\n"
    finally:
        pyficache.remove_remap_file(alias)
        pyficache.clear_file_cache(str(path))


@pytest.mark.parametrize(
    "options",
    [
        {"mode": "rb"},
        {"mode": "w"},
        {"mode": "r+"},
        {"encoding": "utf-8"},
        {"errors": "ignore"},
        {"newline": ""},
        {"buffering": 1},
        {"closefd": False},
        {"opener": object()},
    ],
)
def test_open_rejects_unsupported_options(options):
    with pytest.raises(NotImplementedError):
        pyficache.open(__file__, **options)
