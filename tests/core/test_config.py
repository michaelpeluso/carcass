"""core.config: the project paths resolve to this repository."""
from flytrap.core import config


def test_root_is_repo_root():
    assert (config.ROOT / "pyproject.toml").is_file()
    assert (config.ROOT / "ledger" / "params.yaml").is_file()


def test_data_dir_defaults_to_repo_data():
    assert config.data_dir(None) == config.ROOT / "data"


def test_relative_data_dir_resolves_against_repo(tmp_path):
    assert config.data_dir("elsewhere/data") == config.ROOT / "elsewhere" / "data"
    assert config.data_dir(str(tmp_path)) == tmp_path


def test_connectome_paths_sit_under_data():
    assert config.CONNECTOME.parent.parent == config.DATA
    assert config.RAW.parent == config.CONNECTOME
