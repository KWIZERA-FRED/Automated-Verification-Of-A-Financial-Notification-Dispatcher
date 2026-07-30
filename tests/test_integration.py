import sqlite3
import pytest
from unittest.mock import Mock

from notification_engine import (
    NotificationEngine,
    WalletRepository,
    SMSGatewayClient
)


class SQLiteWalletRepository(WalletRepository):

    def __init__(self, connection):
        self.connection = connection

    def get_status(self, msg_id: str):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT status FROM messages WHERE msg_id=?",
            (msg_id,)
        )
        result = cursor.fetchone()
        if result:
            return result[0]
        return None

    def save_status(self, msg_id: str, phone: str, status: str):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO messages(msg_id, phone, status)
            VALUES (?, ?, ?)
            """,
            (msg_id, phone, status)
        )
        self.connection.commit()


class BrokenSQLiteWalletRepository(WalletRepository):

    def __init__(self, connection):
        self.connection = connection

    def get_status(self, msg_id: str):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT status FROM messages WHERE msg_id=?",
            (msg_id,)
        )
        result = cursor.fetchone()
        if result:
            return result[0]
        return None

    def save_status(self, msg_id: str, phone: str, status: str):
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO msg_logs(msg_id, phone, status)
            VALUES (?, ?, ?)
            """,
            (msg_id, phone, status)
        )
        self.connection.commit()


@pytest.fixture
def database():
    connection = sqlite3.connect(":memory:")
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE messages(
            msg_id TEXT,
            phone TEXT,
            status TEXT
        )
        """
    )
    connection.commit()
    yield connection
    connection.close()


class FakeSMSGateway(SMSGatewayClient):

    def send_sms(self, phone, message):
        return True


def test_successful_dispatch_saves_to_database(database):
    repo = SQLiteWalletRepository(database)
    gateway = FakeSMSGateway()

    engine = NotificationEngine(
        repo,
        gateway
    )

    result = engine.dispatch(
        "MSG100",
        "+250780000000",
        "Integration test"
    )

    assert result == "SENT_PRIMARY"

    cursor = database.cursor()
    cursor.execute(
        "SELECT status FROM messages WHERE msg_id=?",
        ("MSG100",)
    )
    status = cursor.fetchone()

    assert status[0] == "SENT"


def test_mock_lie_unit_test_passes_with_broken_repo():
    """A mock-based unit test still passes even though the real
    repository underneath is broken, because a Mock never checks
    that the SQL or table name is actually valid."""

    repo = Mock(spec=WalletRepository)
    repo.get_status.return_value = None

    gateway = Mock(spec=SMSGatewayClient)
    gateway.send_sms.return_value = True

    engine = NotificationEngine(repo, gateway)

    result = engine.dispatch(
        "MSG200",
        "+250780000000",
        "Mock lie test"
    )

    assert result == "SENT_PRIMARY"
    repo.save_status.assert_called_once_with(
        "MSG200",
        "+250780000000",
        "SENT"
    )


def test_mock_lie_integration_test_fails_with_broken_repo(database):
    """Running the same broken repository against a real SQLite
    database exposes the bug the unit test could not see, since
    msg_logs does not exist in the schema."""

    repo = BrokenSQLiteWalletRepository(database)
    gateway = FakeSMSGateway()

    engine = NotificationEngine(
        repo,
        gateway
    )

    with pytest.raises(sqlite3.OperationalError):
        engine.dispatch(
            "MSG201",
            "+250780000000",
            "Mock lie integration test"
        )

    cursor = database.cursor()
    cursor.execute(
        "SELECT status FROM messages WHERE msg_id=?",
        ("MSG201",)
    )
    assert cursor.fetchone() is None