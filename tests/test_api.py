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
def setup_test_data(db_session):
    building1 = models.Building(
        address="г. Москва, ул. Ленина 1, офис 3", latitude=55.7558, longitude=37.6173
    )
    building2 = models.Building(
        address="г. Санкт-Петербург, Невский проспект 20",
        latitude=59.9343,
        longitude=30.3351,
    )
    db_session.add(building1)
    db_session.add(building2)
    db_session.commit()

    food = models.Activity(name="Еда", level=0)
    meat = models.Activity(name="Мясная продукция", parent=food, level=1)
    dairy = models.Activity(name="Молочная продукция", parent=food, level=1)
    cars = models.Activity(name="Автомобили", level=0)
    db_session.add_all([food, meat, dairy, cars])
    db_session.commit()

    org1 = models.Organization(name='ООО "Рога и Копыта"', building=building1)
    org2 = models.Organization(name="ИП Молочный Двор", building=building1)
    org3 = models.Organization(name='Автосервис "Быстрый старт"', building=building2)

    phone1 = models.PhoneNumber(phone="8-923-666-13-13", organization=org1)
    phone2 = models.PhoneNumber(phone="2-222-222", organization=org1)
    phone3 = models.PhoneNumber(phone="3-333-333", organization=org2)

    org1.activities.append(meat)
    org2.activities.append(dairy)
    org3.activities.append(cars)

    db_session.add_all([org1, org2, org3, phone1, phone2, phone3])
    db_session.commit()

    yield


def test_get_buildings(setup_test_data, client):
    response = client.get("/buildings", headers=HEADERS)
    assert response.status_code == 200

    buildings = response.json()
    assert len(buildings) == 2
    assert buildings[0]["address"] == "г. Москва, ул. Ленина 1, офис 3"
    assert buildings[1]["address"] == "г. Санкт-Петербург, Невский проспект 20"


def test_get_organizations_by_building(setup_test_data, client):
    response = client.get("/buildings", headers=HEADERS)
    building_id = response.json()[0]["id"]

    # Затем получаем организации в этом здании
    response = client.get(
        f"/organizations/search/by-building/{building_id}/",
        headers=HEADERS,
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 2
    assert organizations[0]["name"] == 'ООО "Рога и Копыта"'
    assert organizations[1]["name"] == "ИП Молочный Двор"


def test_get_organizations_by_activity(setup_test_data, client):
    response = client.get("/activities", headers=HEADERS)
    activities = response.json()
    meat_id = next(act["id"] for act in activities if act["name"] == "Мясная продукция")

    response = client.get(
        f"/organizations/search/by-activity/{meat_id}/", headers=HEADERS
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 1
    assert organizations[0]["name"] == 'ООО "Рога и Копыта"'


def test_get_organizations_by_activity_recursive(setup_test_data, client):
    response = client.get("/activities", headers=HEADERS)
    activities = response.json()
    food_id = next(act["id"] for act in activities if act["name"] == "Еда")

    response = client.get(
        f"/organizations/search/by-activity-recursive/{food_id}/", headers=HEADERS
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 2
    org_names = [org["name"] for org in organizations]
    assert 'ООО "Рога и Копыта"' in org_names
    assert "ИП Молочный Двор" in org_names


def test_get_organization_by_id(setup_test_data, client):
    response = client.get("/organizations", headers=HEADERS)
    organizations = response.json()
    org_id = organizations[0]["id"]

    response = client.get(f"/organizations/{org_id}", headers=HEADERS)
    assert response.status_code == 200

    organization = response.json()
    assert organization["id"] == org_id
    assert organization["name"] == 'ООО "Рога и Копыта"'
    assert len(organization["phones"]) == 2
    assert organization["phones"][0]["phone"] in ["8-923-666-13-13", "2-222-222"]
    assert organization["phones"][1]["phone"] in ["8-923-666-13-13", "2-222-222"]
    assert len(organization["activities"]) == 1
    assert organization["activities"][0]["name"] == "Мясная продукция"


def test_search_organizations_by_name(setup_test_data, client):
    response = client.get("/organizations/search/by-name?search=Рога", headers=HEADERS)
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 1
    assert organizations[0]["name"] == 'ООО "Рога и Копыта"'


def test_get_organizations_nearby(setup_test_data, client):
    response = client.get(
        "/organizations/search/nearby?lat=55.75&lon=37.62&radius=10", headers=HEADERS
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 2
    org_names = [org["name"] for org in organizations]
    assert 'ООО "Рога и Копыта"' in org_names
    assert "ИП Молочный Двор" in org_names

    response = client.get(
        "/organizations/search/nearby?lat=59.93&lon=30.33&radius=10", headers=HEADERS
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 1
    assert organizations[0]["name"] == 'Автосервис "Быстрый старт"'


def test_get_organizations_within_area(setup_test_data, client):
    response = client.get(
        "/organizations/search/within?min_lat=55.7&max_lat=55.8&min_lon=37.5&max_lon=37.7",
        headers=HEADERS,
    )
    assert response.status_code == 200

    organizations = response.json()
    assert len(organizations) == 2
    org_names = [org["name"] for org in organizations]
    assert 'ООО "Рога и Копыта"' in org_names
    assert "ИП Молочный Двор" in org_names

    response = client.get(
        "/organizations/search/within?min_lat=0&max_lat=1&min_lon=0&max_lon=1",
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_create_activity_with_max_level(setup_test_data, client):
    response = client.get("/activities", headers=HEADERS)
    activities = response.json()
    meat_id = next(act["id"] for act in activities if act["name"] == "Мясная продукция")

    response = client.post(
        "/activities", json={"name": "Говядина", "parent_id": meat_id}, headers=HEADERS
    )
    assert response.status_code == 200
    beef_activity = response.json()
    assert beef_activity["level"] == 2

    response = client.post(
        "/activities",
        json={"name": "Стейки", "parent_id": beef_activity["id"]},
        headers=HEADERS,
    )
    assert response.status_code == 400
    assert "Activity nesting level cannot exceed 2" in response.json()["detail"]


def test_api_key_validation(client):
    response = client.get("/buildings")
    assert response.status_code == 403

    # Запрос с неверным API-ключом
    response = client.get("/buildings", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 403

    # Запрос с правильным API-ключом
    response = client.get("/buildings", headers=HEADERS)
    assert response.status_code == 200


def test_create_organization(setup_test_data, client):
    response = client.get("/buildings", headers=HEADERS)
    building_id = response.json()[0]["id"]

    response = client.get("/activities", headers=HEADERS)
    activities = response.json()
    dairy_id = next(
        act["id"] for act in activities if act["name"] == "Молочная продукция"
    )

    new_org = {
        "name": "Новая молочная ферма",
        "building_id": building_id,
        "phones": [{"phone": "5-555-555"}, {"phone": "6-666-666"}],
        "activity_ids": [dairy_id],
    }

    response = client.post("/organizations", json=new_org, headers=HEADERS)
    assert response.status_code == 200

    created_org = response.json()
    assert created_org["name"] == "Новая молочная ферма"
    assert created_org["building_id"] == building_id
    assert len(created_org["phones"]) == 2
    assert len(created_org["activities"]) == 1
    assert created_org["activities"][0]["name"] == "Молочная продукция"

    response = client.get(
        f"/organizations/search/by-building/{building_id}/", headers=HEADERS
    )
    organizations = response.json()
    org_names = [org["name"] for org in organizations]
    assert "Новая молочная ферма" in org_names


def test_get_nonexistent_organization(setup_test_data, client):
    response = client.get("/organizations/999", headers=HEADERS)
    assert response.status_code == 404
    assert "Organization not found" in response.json()["detail"]


def test_invalid_phone_format(setup_test_data, client):
    response = client.get("/buildings", headers=HEADERS)
    building_id = response.json()[0]["id"]

    response = client.get("/activities", headers=HEADERS)
    activities = response.json()
    dairy_id = next(
        act["id"] for act in activities if act["name"] == "Молочная продукция"
    )

    invalid_org = {
        "name": "Организация с плохим телефоном",
        "building_id": building_id,
        "phones": [{"phone": "invalid-phone-number"}],
        "activity_ids": [dairy_id],
    }

    response = client.post("/organizations", json=invalid_org, headers=HEADERS)
    assert response.status_code == 422
    assert "Invalid phone number format" in str(response.json())

    valid_org = {
        "name": "Организация с валидным телефоном",
        "building_id": building_id,
        "phones": [{"phone": "+7 (923) 666-13-13"}],
        "activity_ids": [dairy_id],
    }

    response = client.post("/organizations", json=valid_org, headers=HEADERS)
    assert response.status_code == 200
