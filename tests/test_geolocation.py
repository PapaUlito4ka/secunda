import math

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app import models
from app.db import get_db, Base


API_KEY = "super-secret-key"
HEADERS = {"X-API-Key": API_KEY}


def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Радиус Земли в км

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) * math.sin(dlat / 2) + math.cos(
        math.radians(lat1)
    ) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) * math.sin(dlon / 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c

    return distance


@pytest.fixture(scope="session")
def engine():
    SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

    return create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture(scope="function")
def db_session(engine):
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def setup_geolocation_test_data(db_session):
    building1 = models.Building(
        address="г. Москва, Красная площадь", latitude=55.7539, longitude=37.6208
    )

    building2 = models.Building(
        address="г. Москва, Тверская ул., 1", latitude=55.7617, longitude=37.6076
    )

    building3 = models.Building(
        address="г. Санкт-Петербург, Дворцовая площадь",
        latitude=59.9393,
        longitude=30.3159,
    )

    db_session.add_all([building1, building2, building3])
    db_session.commit()

    # Добавляем организации
    org1 = models.Organization(name="Организация в центре", building=building1)
    org2 = models.Organization(name="Организация в Тверской", building=building2)
    org3 = models.Organization(name="Организация в Питере", building=building3)

    db_session.add_all([org1, org2, org3])
    db_session.commit()

    yield


def test_geolocation_accuracy(setup_geolocation_test_data, client):
    moscow_center = (55.7539, 37.6208)

    # Ищем в радиусе 800 м
    response = client.get(
        f"/organizations/search/nearby?lat={moscow_center[0]}&lon={moscow_center[1]}&radius=0.8",
        headers=HEADERS,
    )
    assert response.status_code == 200
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Организация в центре" in org_names
    assert "Организация в Тверской" not in org_names
    assert "Организация в Питере" not in org_names

    # Ищем в радиусе 10 км
    response = client.get(
        f"/organizations/search/nearby?lat={moscow_center[0]}&lon={moscow_center[1]}&radius=10",
        headers=HEADERS,
    )
    assert response.status_code == 200
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Организация в центре" in org_names
    assert "Организация в Тверской" in org_names
    assert "Организация в Питере" not in org_names

    # Ищем в радиусе 400 км
    response = client.get(
        f"/organizations/search/nearby?lat={moscow_center[0]}&lon={moscow_center[1]}&radius=400",
        headers=HEADERS,
    )
    assert response.status_code == 200
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Организация в центре" in org_names
    assert "Организация в Тверской" in org_names
    assert "Организация в Питере" not in org_names


def test_geolocation_edge_cases(setup_geolocation_test_data, client):
    equator_point = (0.0, 0.0)
    response = client.get(
        f"/organizations/search/nearby?lat={equator_point[0]}&lon={equator_point[1]}&radius=1000",
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert len(response.json()) == 0

    response = client.get(
        "/organizations/search/nearby?lat=55.75&lon=37.62&radius=-5", headers=HEADERS
    )
    assert response.status_code == 200

    response = client.get(
        "/organizations/search/nearby?lat=100&lon=37.62&radius=5", headers=HEADERS
    )
    assert response.status_code == 200

    response = client.get(
        "/organizations/search/nearby?lat=55.75&lon=200&radius=5", headers=HEADERS
    )
    assert response.status_code == 200


def test_geolocation_with_known_distances(setup_geolocation_test_data, client):
    response = client.get("/buildings", headers=HEADERS)
    buildings = response.json()

    moscow_center = next(b for b in buildings if "Красная площадь" in b["address"])
    tverskaya = next(b for b in buildings if "Тверская" in b["address"])

    distance = haversine(
        moscow_center["latitude"],
        moscow_center["longitude"],
        tverskaya["latitude"],
        tverskaya["longitude"],
    )

    response = client.get(
        f"/organizations/search/nearby?lat={moscow_center['latitude']}&"
        f"lon={moscow_center['longitude']}&radius={distance + 0.5}",
        headers=HEADERS,
    )
    assert response.status_code == 200
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Организация в центре" in org_names
    assert "Организация в Тверской" in org_names

    response = client.get(
        f"/organizations/search/nearby?lat={moscow_center['latitude']}&"
        f"lon={moscow_center['longitude']}&radius={max(0.1, distance - 0.5)}",
        headers=HEADERS,
    )
    assert response.status_code == 200
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Организация в центре" in org_names
    assert "Организация в Тверская" not in org_names
