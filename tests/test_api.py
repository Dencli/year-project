import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.predictor import loaded_data

client = TestClient(app)


valid_data = {
    'animal_type': 'cat',
    'primary_color': 'gray tabby',
    'secondary_color': None,
    'sex': 'Female',
    'intake_condition': 'normal',
    'intake_type': 'stray',
    'intake_subtype': 'otc',
    'reason_for_intake': None,
    'jurisdiction': 'Long Beach',
    'latitude': 33.7610023,
    'longitude': -118.1526611,
    'age_group': '3-7 лет',
    'intake_month': 1,
    'intake_year': 2018,
}


def test_health() -> None:
    response = client.get('/health')

    assert response.status_code == 200
    data = response.json()

    assert data['status'] == 'OK'
    assert data['model_loaded'] is True


def test_info() -> None:
    response = client.get('/info')
    assert response.status_code == 200

    data = response.json()

    assert data['name'] == 'Home_finder'
    assert data['model'] == 'Logistic_Regression'
    assert data['model_version'] == '1.0'


def test_forward() -> None:
    response = client.post('/forward', json=valid_data)
    assert response.status_code == 200

    data = response.json()

    assert data['prediction'] in [0, 1]
    assert 0 <= data['probability'] <= 1
    assert 0 <= data['threshold'] <= 1
    assert data['model_version'] == '1.0'
    assert data['prediction'] == 0
    assert data['probability'] == pytest.approx(0.03336267402749212)


@pytest.mark.parametrize(
    'field, value',
    [
        ('intake_month', 13),
        ('animal_type', 'elephant'),
        ('latitude', 100),
        ('longitude', 200),
        ('intake_year', 'hello'),
    ],
)
def test_forward_invalid_data(field: str, value: str | int) -> None:
    invalid_data = valid_data.copy()
    invalid_data[field] = value

    response = client.post('/forward', json=invalid_data)
    assert response.status_code == 422


def test_health_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(loaded_data, 'model', None)
    response = client.get('/health')
    assert response.status_code == 503


def test_forward_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(loaded_data, 'model', None)
    response = client.post('/forward', json=valid_data)
    assert response.status_code == 503
    assert client.get('/history').json()['total'] == 0


def test_openapi() -> None:
    response = client.get('/openapi.json')
    assert response.status_code == 200
    paths = response.json()['paths']
    forward = paths['/forward']['post']
    request = forward['requestBody']['content']['application/json']['schema']
    response = forward['responses']['200']['content']['application/json']['schema']
    assert request['$ref'] == '#/components/schemas/AnimalInput'
    assert response['$ref'] == '#/components/schemas/PredictionResponse'
    assert paths['/history']['delete']['security'] == [{'OAuth2PasswordBearer': []}]
