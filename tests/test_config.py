import pytest

from app.config import REQUIRED_VARIABLES, ConfigError, load_settings

VALUES = {
    "RNGD_BASE_URL": "https://example.test/v1",
    "RNGD_API_KEY": "secret-test-key",
    "RNGD_MODEL": "test-model",
}


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    # setenv 후 delenv: load_dotenv가 넣은 값까지 테스트 뒤에 되돌린다.
    for name in REQUIRED_VARIABLES:
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    return tmp_path / ".env"


def write_env(path, values):
    path.write_text("\n".join(f"{k}={v}" for k, v in values.items()), encoding="utf-8")


def test_missing_key_names_only_the_missing_variable(env_file):
    write_env(env_file, {k: v for k, v in VALUES.items() if k != "RNGD_API_KEY"})
    with pytest.raises(ConfigError) as error:
        load_settings(env_file)
    assert "RNGD_API_KEY" in str(error.value)
    assert "RNGD_MODEL" not in str(error.value)


def test_error_does_not_contain_key(env_file):
    write_env(env_file, VALUES | {"RNGD_MODEL": ""})
    with pytest.raises(ConfigError) as error:
        load_settings(env_file)
    assert "RNGD_MODEL" in str(error.value)
    assert VALUES["RNGD_API_KEY"] not in str(error.value)


def test_loads_values_and_hides_key_in_repr(env_file):
    write_env(env_file, VALUES)
    settings = load_settings(env_file)
    assert settings.api_key == VALUES["RNGD_API_KEY"]
    assert VALUES["RNGD_API_KEY"] not in repr(settings)
