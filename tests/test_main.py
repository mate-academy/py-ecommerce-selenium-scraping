from types import SimpleNamespace

import pytest

from app.main import _find_load_more_button


@pytest.mark.parametrize("selector", ["button.btn-default", "a.btn-default"])
def test_find_load_more_button_accepts_default_styled_controls(selector):
    button = SimpleNamespace(
        text="Load more",
        is_displayed=lambda: True,
        is_enabled=lambda: True,
    )
    driver = SimpleNamespace(
        find_elements=lambda by, css_selector: (
            [button] if css_selector == selector else []
        )
    )

    assert _find_load_more_button(driver) is button