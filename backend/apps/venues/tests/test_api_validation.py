import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.venues.models import Venue


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _layout_url(venue: Venue) -> str:
    return f"/api/organizations/{venue.organization_id}/venues/{venue.id}/layout/"


@pytest.mark.django_db
def test_import_requires_at_least_one_row_per_section(owner: User, venue: Venue) -> None:
    response = _client_for(owner).post(
        _layout_url(venue),
        {"sections": [{"name": "A", "rows": []}]},
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_import_requires_at_least_one_seat_per_row(owner: User, venue: Venue) -> None:
    response = _client_for(owner).post(
        _layout_url(venue),
        {"sections": [{"name": "A", "rows": [{"name": "1", "seats": []}]}]},
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_import_rejects_duplicate_seat_labels_within_row(owner: User, venue: Venue) -> None:
    response = _client_for(owner).post(
        _layout_url(venue),
        {
            "sections": [
                {
                    "name": "A",
                    "rows": [
                        {
                            "name": "1",
                            "seats": [
                                {"label": "1", "x": 0, "y": 0},
                                {"label": "1", "x": 1, "y": 0},
                            ],
                        }
                    ],
                }
            ],
        },
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_import_rejects_duplicate_section_names(owner: User, venue: Venue) -> None:
    row = {"name": "1", "seats": [{"label": "1", "x": 0, "y": 0}]}
    response = _client_for(owner).post(
        _layout_url(venue),
        {
            "sections": [
                {"name": "A", "rows": [row]},
                {"name": "A", "rows": [row]},
            ],
        },
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_import_rejects_invalid_seat_type(owner: User, venue: Venue) -> None:
    response = _client_for(owner).post(
        _layout_url(venue),
        {
            "sections": [
                {
                    "name": "A",
                    "rows": [
                        {
                            "name": "1",
                            "seats": [{"label": "1", "x": 0, "y": 0, "seat_type": "vip"}],
                        }
                    ],
                }
            ],
        },
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_valid_import_returns_summary(owner: User, venue: Venue) -> None:
    response = _client_for(owner).post(
        _layout_url(venue),
        {
            "sections": [
                {
                    "name": "A",
                    "rows": [{"name": "1", "seats": [{"label": "1", "x": 0, "y": 0}]}],
                }
            ],
        },
        format="json",
    )

    assert response.status_code == 200
    assert response.data == {"sections": 1, "rows": 1, "seats": 1}


@pytest.mark.django_db
def test_layout_export_roundtrips_import(owner: User, venue: Venue) -> None:
    client = _client_for(owner)
    client.post(
        _layout_url(venue),
        {
            "sections": [
                {
                    "name": "A",
                    "rows": [{"name": "1", "seats": [{"label": "1", "x": 1.5, "y": 2.5}]}],
                }
            ],
        },
        format="json",
    )

    response = client.get(_layout_url(venue))

    assert response.status_code == 200
    assert response.data["sections"][0]["name"] == "A"
    assert response.data["sections"][0]["rows"][0]["seats"][0]["label"] == "1"
