"""
tests/test_xvg.py
"""

from analysis.xvg import parse_xvg


SAMPLE_XVG = """# This file was created by gmx rms
# Command line:
#   gmx rms -s md.tpr -f final_pbc.xtc -o rmsd.xvg
@    title "RMSD"
@    xaxis  label "Time (ps)"
@    yaxis  label "RMSD (nm)"
@TYPE xy
@ s0 legend "Backbone"
    0.0000    0.0000
   10.0000    0.0512
   20.0000    0.0734
   30.0000    0.0699
"""


def test_parse_xvg_basic(tmp_path):
    f = tmp_path / "rmsd.xvg"
    f.write_text(SAMPLE_XVG)
    data = parse_xvg(f)

    assert data.title == "RMSD"
    assert data.xlabel == "Time (ps)"
    assert data.ylabel == "RMSD (nm)"
    assert data.legends == ["Backbone"]
    assert data.column_count() == 2
    assert data.columns[0] == [0.0, 10.0, 20.0, 30.0]
    assert data.columns[1] == [0.0, 0.0512, 0.0734, 0.0699]


def test_parse_xvg_missing_file_raises(tmp_path):
    missing = tmp_path / "nope.xvg"
    try:
        parse_xvg(missing)
        assert False, "expected FileNotFoundError"
    except FileNotFoundError:
        pass


def test_parse_xvg_skips_malformed_rows(tmp_path):
    text = SAMPLE_XVG + "this is not data\n"
    f = tmp_path / "rmsd2.xvg"
    f.write_text(text)
    data = parse_xvg(f)
    assert len(data.columns[0]) == 4  # malformed trailing line ignored


def test_parse_xvg_empty_file(tmp_path):
    f = tmp_path / "empty.xvg"
    f.write_text("")
    data = parse_xvg(f)
    assert data.columns == []
    assert data.column_count() == 0
