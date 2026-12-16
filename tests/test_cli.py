"""The ``pastel`` command."""

import json

import pytest

from soc_pastel.cli import main
from soc_pastel.sim.simulator import PASTEL_CPP, PASTEL_HDL, PASTEL_INCDIRS


def test_hdl_files_lists_what_pastel_adds_to_every_model(capsys):
    assert main(["hdl-files"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        *(f"+incdir+{d}" for d in PASTEL_INCDIRS),
        *map(str, PASTEL_HDL),
        *map(str, PASTEL_CPP),
    ]
    assert all(line.removeprefix("+incdir+") for line in lines)  # no blank entries


def test_hdl_files_as_json(capsys):
    assert main(["hdl-files", "--json"]) == 0
    lists = json.loads(capsys.readouterr().out)
    assert lists == {
        "hdl": [str(p) for p in PASTEL_HDL],
        "cpp": [str(p) for p in PASTEL_CPP],
        "incdirs": [str(p) for p in PASTEL_INCDIRS],
    }


def test_every_listed_file_exists(capsys):
    main(["hdl-files", "--json"])
    lists = json.loads(capsys.readouterr().out)
    from pathlib import Path

    assert all(Path(f).is_file() for f in lists["hdl"] + lists["cpp"])
    assert all(Path(d).is_dir() for d in lists["incdirs"])


def test_cores_path_is_gone():
    with pytest.raises(SystemExit):
        main(["cores-path"])
