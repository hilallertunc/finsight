import pytest

from stream_processing import velocity


@pytest.fixture(autouse=True)
def clean_velocity_state():
    # her testten önce hız kuralının hafızasını temizle
    velocity.recent.clear()