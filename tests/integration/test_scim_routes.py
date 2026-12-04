"""Tests for SCIM user deletion.

Covers:
- `DELETE /scim/v2/Users/<id>` removes the user and the polls they own,
  the same as the admin "Delete user" action.
- Inactive users are deleted as well; unknown ids answer 404.
"""

from __future__ import annotations

import pytest
from flask.testing import FlaskClient
from sqlalchemy.orm import Session

from struudel.config import settings
from struudel.models.poll import Poll, PollResponseMode, PollStatus, PollVisibility
from struudel.models.user import User
from tests.conftest import make_user

TOKEN = "scim-test-token-0123456789"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture(autouse=True)
def _scim_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "scim_token", TOKEN)


def test_scim_delete_removes_user_and_owned_polls(db_session: Session, client: FlaskClient) -> None:
    owner = make_user(db_session)
    poll = Poll(
        title="Owned",
        status=PollStatus.ACTIVE,
        visibility=PollVisibility.PRIVATE,
        response_mode=PollResponseMode.YES_NO_MAYBE,
        attributes={},
        created_by_id=owner.id,
    )
    db_session.add(poll)
    db_session.flush()
    owner_id, poll_id = owner.id, poll.id

    response = client.delete(f"/scim/v2/Users/{owner_id}", headers=AUTH)

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(User, owner_id) is None
    assert db_session.get(Poll, poll_id) is None


def test_scim_delete_removes_inactive_user(db_session: Session, client: FlaskClient) -> None:
    user = make_user(db_session, is_active=False)
    user_id = user.id

    response = client.delete(f"/scim/v2/Users/{user_id}", headers=AUTH)

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(User, user_id) is None


def test_scim_delete_unknown_user_is_404(client: FlaskClient) -> None:
    response = client.delete("/scim/v2/Users/999999", headers=AUTH)

    assert response.status_code == 404
