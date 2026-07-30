from unittest.mock import Mock
import pytest

from notification_engine import (
    NotificationEngine,
    WalletRepository,
    SMSGatewayClient
)


def test_valid_phone_number():
    repo = Mock(spec=WalletRepository)
    repo.get_status.return_value = None

    gateway = Mock(spec=SMSGatewayClient)
    gateway.send_sms.return_value = True

    engine = NotificationEngine(repo, gateway)

    result = engine.dispatch(
        "MSG001",
        "+250780000000",
        "Hello"
    )

    assert result == "SENT_PRIMARY"


def test_invalid_phone_number_missing_plus():
    repo = Mock(spec=WalletRepository)
    gateway = Mock(spec=SMSGatewayClient)

    engine = NotificationEngine(repo, gateway)

    with pytest.raises(ValueError):
        engine.dispatch(
            "MSG001",
            "0780000000",
            "Hello"
        )

    repo.get_status.assert_not_called()


def test_invalid_phone_number_bad_country_code():
    repo = Mock(spec=WalletRepository)
    gateway = Mock(spec=SMSGatewayClient)

    engine = NotificationEngine(repo, gateway)

    with pytest.raises(ValueError):
        engine.dispatch(
            "MSG001",
            "+00012",
            "Hello"
        )

    repo.get_status.assert_not_called()


def test_idempotency_already_sent():
    repo = Mock(spec=WalletRepository)
    primary = Mock(spec=SMSGatewayClient)

    repo.get_status.return_value = "SENT"

    engine = NotificationEngine(repo, primary)

    result = engine.dispatch(
        "MSG001",
        "+250780000000",
        "Hello"
    )

    assert result == "ALREADY_SENT"

    primary.send_sms.assert_not_called()
    repo.save_status.assert_not_called()


def test_retry_logic_primary_gateway():
    repo = Mock(spec=WalletRepository)
    primary = Mock(spec=SMSGatewayClient)

    repo.get_status.return_value = None

    primary.send_sms.side_effect = [
        Exception("Network Error"),
        True
    ]

    engine = NotificationEngine(repo, primary)

    result = engine.dispatch(
        "MSG002",
        "+250780000000",
        "Retry test"
    )

    assert result == "SENT_PRIMARY"
    assert primary.send_sms.call_count == 2

    repo.save_status.assert_called_once_with(
        "MSG002",
        "+250780000000",
        "SENT"
    )


def test_fallback_gateway_failover():
    repo = Mock(spec=WalletRepository)
    primary = Mock(spec=SMSGatewayClient)
    backup = Mock(spec=SMSGatewayClient)

    repo.get_status.return_value = None

    primary.send_sms.side_effect = [
        Exception("Failure 1"),
        Exception("Failure 2")
    ]

    backup.send_sms.return_value = True

    engine = NotificationEngine(
        repo,
        primary,
        backup
    )

    result = engine.dispatch(
        "MSG003",
        "+250780000000",
        "Backup gateway test"
    )

    assert result == "SENT_BACKUP"
    assert primary.send_sms.call_count == 2

    backup.send_sms.assert_called_once_with(
        "+250780000000",
        "Backup gateway test"
    )

    repo.save_status.assert_called_once_with(
        "MSG003",
        "+250780000000",
        "SENT_BACKUP"
    )


def test_complete_failure_path():
    repo = Mock(spec=WalletRepository)
    primary = Mock(spec=SMSGatewayClient)
    backup = Mock(spec=SMSGatewayClient)

    repo.get_status.return_value = None

    primary.send_sms.side_effect = Exception("Primary failed")
    backup.send_sms.side_effect = Exception("Backup failed")

    engine = NotificationEngine(
        repo,
        primary,
        backup
    )

    with pytest.raises(RuntimeError):
        engine.dispatch(
            "MSG004",
            "+250780000000",
            "Failure test"
        )

    repo.save_status.assert_called_once_with(
        "MSG004",
        "+250780000000",
        "FAILED"
    )