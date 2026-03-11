import requests

for pw in ['test123', 'password', '1234', 'test', '12345678', 'abc123']:
    res = requests.post('http://127.0.0.1:8000/auth/citizen/login',
        json={'phone': '9999999999', 'password': pw})
    if res.status_code == 200:
        print(f'LOGIN OK with password: {pw}')
        print(res.json())
        break
    else:
        detail = res.json().get('detail', '')
        print(f'  {pw}: {res.status_code} - {detail}')
