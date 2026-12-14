"""Tests for Intergas Xtend buttons."""
from unittest.mock import AsyncMock, MagicMock

from custom_components.intergas_xtend.button import (
    IntergasXtendPollNowButton,
    async_setup_entry,
)


async def test_poll_now_requests_refresh():
    """The poll-now button requests an immediate coordinator refresh."""
    coordinator = MagicMock()
    coordinator.async_request_refresh = AsyncMock()
    entry = MagicMock()
    entry.entry_id = "test_entry"
    entry.runtime_data.coordinator = coordinator

    button = IntergasXtendPollNowButton(entry)
    await button.async_press()

    coordinator.async_request_refresh.assert_awaited_once()


async def test_button_platform_setup():
    """The button platform adds a poll-now entity."""
    entry = MagicMock()
    entry.entry_id = "test_entry"
    entry.runtime_data.coordinator = MagicMock()
    async_add_entities = MagicMock()

    await async_setup_entry(MagicMock(), entry, async_add_entities)

    entities = async_add_entities.call_args.args[0]
    assert len(entities) == 1
    assert isinstance(entities[0], IntergasXtendPollNowButton)
